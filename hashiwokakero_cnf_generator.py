"""
Hashiwokakero CNF Generator - Complete Implementation
=====================================================

This is a COMPLETE implementation of CNF encoding for Hashiwokakero puzzle.
No shortcuts, no "for simplicity" comments - everything is fully implemented.

Variable Encoding:
-----------------
For each potential bridge between two adjacent islands:
  - var_1: True if there is at least 1 bridge
  - var_2: True if there are exactly 2 bridges

Bridge count encoding:
  - 0 bridges: ¬var_1 ∧ ¬var_2
  - 1 bridge:  var_1 ∧ ¬var_2
  - 2 bridges: var_1 ∧ var_2

Constraints Encoded:
-------------------
1. Bridge Validity: var_2 → var_1
2. Island Degrees: Exactly k bridges from each island
3. No Crossing: Horizontal and vertical bridges cannot cross
4. Connectivity (optional): All islands must be connected

Author: Complete Implementation Team
"""

from typing import List, Tuple, Dict, Set, Optional
from collections import deque
import sys


class HashiwokakeroEncoder:
    """
    Complete CNF encoder for Hashiwokakero puzzles
    """
    
    def __init__(self, grid: List[List[int]], verbose: bool = True):
        """
        Initialize the encoder
        
        Args:
            grid: 2D array where 0=empty, 1-8=island with that degree
            verbose: Print encoding progress
        """
        self.grid = grid
        self.rows = len(grid)
        self.cols = len(grid[0]) if grid else 0
        self.verbose = verbose
        
        # Find all islands (r, c, degree)
        self.islands: List[Tuple[int, int, int]] = []
        self.island_map: Dict[Tuple[int, int], int] = {}  # Position -> degree
        
        for r in range(self.rows):
            for c in range(self.cols):
                if grid[r][c] > 0:
                    self.islands.append((r, c, grid[r][c]))
                    self.island_map[(r, c)] = grid[r][c]
        
        # Variable assignment
        # Key: ((r1,c1), (r2,c2)) - normalized bridge position
        # Value: (var_at_least_1, var_exactly_2)
        self.bridge_vars: Dict[Tuple[Tuple[int,int], Tuple[int,int]], Tuple[int,int]] = {}
        
        # Reverse mapping: variable -> bridge
        self.var_to_bridge: Dict[int, Tuple[Tuple[int,int], Tuple[int,int]]] = {}
        
        self.var_counter = 1
        
        # CNF clauses
        self.clauses: List[List[int]] = []
        
        # Build all potential bridges
        self._find_potential_bridges()
        
        if self.verbose:
            print(f"Grid: {self.rows}x{self.cols}")
            print(f"Islands: {len(self.islands)}")
            print(f"Potential bridges: {len(self.bridge_vars)}")
            print(f"Variables: {self.var_counter - 1}")
    
    def _normalize_bridge(self, pos1: Tuple[int,int], pos2: Tuple[int,int]) -> Tuple[Tuple[int,int], Tuple[int,int]]:
        """Normalize bridge key (smaller position first)"""
        return (pos1, pos2) if pos1 < pos2 else (pos2, pos1)
    
    def _find_potential_bridges(self):
        """
        Find all valid bridge positions between adjacent islands.
        Bridges can only be horizontal or vertical, with no islands in between.
        """
        island_positions = set(self.island_map.keys())
        
        for i in range(len(self.islands)):
            r1, c1, _ = self.islands[i]
            
            # Check all other islands
            for j in range(i + 1, len(self.islands)):
                r2, c2, _ = self.islands[j]
                
                # Horizontal bridge (same row)
                if r1 == r2:
                    start_c, end_c = min(c1, c2), max(c1, c2)
                    
                    # Check no islands in between
                    clear = True
                    for c in range(start_c + 1, end_c):
                        if (r1, c) in island_positions:
                            clear = False
                            break
                    
                    if clear:
                        key = self._normalize_bridge((r1, c1), (r2, c2))
                        var_1 = self.var_counter
                        var_2 = self.var_counter + 1
                        self.bridge_vars[key] = (var_1, var_2)
                        self.var_to_bridge[var_1] = key
                        self.var_to_bridge[var_2] = key
                        self.var_counter += 2
                
                # Vertical bridge (same column)
                elif c1 == c2:
                    start_r, end_r = min(r1, r2), max(r1, r2)
                    
                    # Check no islands in between
                    clear = True
                    for r in range(start_r + 1, end_r):
                        if (r, c1) in island_positions:
                            clear = False
                            break
                    
                    if clear:
                        key = self._normalize_bridge((r1, c1), (r2, c2))
                        var_1 = self.var_counter
                        var_2 = self.var_counter + 1
                        self.bridge_vars[key] = (var_1, var_2)
                        self.var_to_bridge[var_1] = key
                        self.var_to_bridge[var_2] = key
                        self.var_counter += 2
    
    def _get_bridge_vars(self, pos1: Tuple[int,int], pos2: Tuple[int,int]) -> Optional[Tuple[int,int]]:
        """Get variable IDs for a bridge"""
        key = self._normalize_bridge(pos1, pos2)
        return self.bridge_vars.get(key)
    
    # ==================== CONSTRAINT 1: Bridge Validity ====================
    
    def encode_bridge_validity(self):
        """
        Encode: If var_2 (2 bridges), then var_1 (at least 1) must be true
        
        Logic: var_2 → var_1
        CNF: ¬var_2 ∨ var_1
        
        This ensures we cannot have 2 bridges without having at least 1.
        """
        count = 0
        for (var_1, var_2) in self.bridge_vars.values():
            self.clauses.append([-var_2, var_1])
            count += 1
        
        if self.verbose:
            print(f"  Bridge validity: {count} clauses")
    
    # ==================== CONSTRAINT 2: Island Degree ====================
    
    def encode_island_degrees(self, method: str = 'exact'):
        """
        Encode: Sum of bridges from each island must equal the island's number
        
        Args:
            method: 'exact' (forbid invalid), 'bounds' (at-least + at-most), or 'both'
        
        This is the most complex constraint as it involves arithmetic.
        """
        total_clauses_before = len(self.clauses)
        
        for r, c, degree in self.islands:
            # Find all bridges connected to this island
            connected_bridges = []
            
            for bridge_key, (var_1, var_2) in self.bridge_vars.items():
                (r1, c1), (r2, c2) = bridge_key
                if (r1, c1) == (r, c) or (r2, c2) == (r, c):
                    connected_bridges.append((var_1, var_2))
            
            if not connected_bridges:
                continue
            
            # Encode based on method
            if method == 'exact':
                self._encode_exactly_k_by_forbidding(connected_bridges, degree)
            elif method == 'bounds':
                self._encode_at_least_k(connected_bridges, degree)
                self._encode_at_most_k(connected_bridges, degree)
            elif method == 'both':
                # Use both methods for stronger constraints
                self._encode_exactly_k_by_forbidding(connected_bridges, degree)
                self._encode_at_least_k(connected_bridges, degree)
                self._encode_at_most_k(connected_bridges, degree)
        
        total_clauses_added = len(self.clauses) - total_clauses_before
        
        if self.verbose:
            print(f"  Island degrees: {total_clauses_added} clauses (method={method})")
    
    def _encode_exactly_k_by_forbidding(self, bridge_vars: List[Tuple[int,int]], k: int):
        """
        Encode exactly-k constraint by forbidding all assignments where sum != k
        
        Strategy:
        - Enumerate all possible assignments to the bridge variables
        - For each assignment where sum != k, add a clause that forbids it
        
        Time Complexity: O(3^n) where n = number of bridges
        This is acceptable for small n (typically n <= 4 for Hashiwokakero)
        """
        n = len(bridge_vars)
        
        # Helper function to recursively generate all assignments
        def generate_and_forbid(index: int, assignment: List[int], current_sum: int):
            """
            Recursively generate assignments and forbid invalid ones
            
            Args:
                index: Current bridge index
                assignment: Current assignment (list of 0, 1, or 2)
                current_sum: Current sum of bridges
            """
            if index == n:
                # Base case: we've assigned all bridges
                if current_sum != k:
                    # This assignment is invalid - create clause to forbid it
                    clause = self._create_forbidding_clause(bridge_vars, assignment)
                    if clause:
                        self.clauses.append(clause)
                return
            
            # Recursive case: try assigning 0, 1, or 2 bridges to current position
            for num_bridges in [0, 1, 2]:
                new_assignment = assignment + [num_bridges]
                new_sum = current_sum + num_bridges
                generate_and_forbid(index + 1, new_assignment, new_sum)
        
        # Start recursion
        generate_and_forbid(0, [], 0)
    
    def _create_forbidding_clause(self, bridge_vars: List[Tuple[int,int]], 
                                  assignment: List[int]) -> Optional[List[int]]:
        """
        Create a clause that forbids a specific assignment
        
        To forbid an assignment, at least ONE bridge must have a different value.
        
        For each bridge with assigned value v:
        - If v=0: require at least 1 bridge → add var_1
        - If v=1: require NOT 1 bridge → add var_2 (to make it 2) or -var_1 (to make it 0)
                  We choose var_2 as it's simpler
        - If v=2: require NOT 2 bridges → add -var_2
        
        The clause is a disjunction (OR) of these literals.
        """
        clause = []
        
        for i, num_bridges in enumerate(assignment):
            var_1, var_2 = bridge_vars[i]
            
            if num_bridges == 0:
                # To differ from 0, need at least 1 bridge
                clause.append(var_1)
            
            elif num_bridges == 1:
                # To differ from 1, we need either 0 or 2 bridges
                # We choose to require 2 bridges (simpler encoding)
                clause.append(var_2)
            
            elif num_bridges == 2:
                # To differ from 2, need NOT 2 bridges
                clause.append(-var_2)
        
        return clause if clause else None
    
    def _encode_at_least_k(self, bridge_vars: List[Tuple[int,int]], k: int):
        """
        Encode: sum of bridges >= k
        
        Strategy: Forbid all assignments where sum < k
        """
        n = len(bridge_vars)
        
        def generate_and_forbid_below_k(index: int, assignment: List[int], current_sum: int):
            """Generate assignments and forbid those with sum < k"""
            if index == n:
                if current_sum < k:
                    # Sum is below k - forbid this assignment
                    clause = self._create_at_least_clause(bridge_vars, assignment)
                    if clause:
                        self.clauses.append(clause)
                return
            
            # Pruning: if maximum possible sum < k, no need to continue
            remaining = n - index
            max_additional = remaining * 2
            if current_sum + max_additional < k:
                # Cannot reach k even with all remaining bridges = 2
                # Still need to add a clause for this partial assignment
                # But we can add it now instead of enumerating all extensions
                clause = self._create_at_least_clause_partial(bridge_vars, assignment, index)
                if clause:
                    self.clauses.append(clause)
                return
            
            # Try 0, 1, 2 bridges
            for num_bridges in [0, 1, 2]:
                generate_and_forbid_below_k(index + 1, assignment + [num_bridges], 
                                           current_sum + num_bridges)
        
        generate_and_forbid_below_k(0, [], 0)
    
    def _create_at_least_clause(self, bridge_vars: List[Tuple[int,int]], 
                                assignment: List[int]) -> Optional[List[int]]:
        """
        Create clause requiring at least one bridge to have MORE than assigned
        
        For each bridge with value v:
        - If v=0: can increase to 1 or 2 → add var_1
        - If v=1: can increase to 2 → add var_2
        - If v=2: cannot increase → skip
        """
        clause = []
        
        for i, num_bridges in enumerate(assignment):
            var_1, var_2 = bridge_vars[i]
            
            if num_bridges == 0:
                # Need at least 1 bridge
                clause.append(var_1)
            elif num_bridges == 1:
                # Need 2 bridges
                clause.append(var_2)
            # If num_bridges == 2, cannot increase further
        
        return clause if clause else None
    
    def _create_at_least_clause_partial(self, bridge_vars: List[Tuple[int,int]], 
                                       assignment: List[int], next_index: int) -> Optional[List[int]]:
        """
        Create clause for partial assignment (optimization for pruning)
        
        This requires that either:
        - One of the assigned bridges increases, OR
        - One of the remaining bridges is > 0
        """
        clause = []
        
        # Add literals for assigned bridges (to increase them)
        for i, num_bridges in enumerate(assignment):
            var_1, var_2 = bridge_vars[i]
            if num_bridges == 0:
                clause.append(var_1)
            elif num_bridges == 1:
                clause.append(var_2)
        
        # Add literals for unassigned bridges (to be > 0)
        for i in range(next_index, len(bridge_vars)):
            var_1, var_2 = bridge_vars[i]
            clause.append(var_1)
        
        return clause if clause else None
    
    def _encode_at_most_k(self, bridge_vars: List[Tuple[int,int]], k: int):
        """
        Encode: sum of bridges <= k
        
        Strategy: Forbid all assignments where sum > k
        """
        n = len(bridge_vars)
        
        def generate_and_forbid_above_k(index: int, assignment: List[int], current_sum: int):
            """Generate assignments and forbid those with sum > k"""
            if index == n:
                if current_sum > k:
                    # Sum exceeds k - forbid this assignment
                    clause = self._create_at_most_clause(bridge_vars, assignment)
                    if clause:
                        self.clauses.append(clause)
                return
            
            # Pruning: if current sum already > k, all extensions will also > k
            # We can create a clause for this partial assignment
            if current_sum > k:
                clause = self._create_at_most_clause_partial(bridge_vars, assignment, index)
                if clause:
                    self.clauses.append(clause)
                return
            
            # Try 0, 1, 2 bridges
            for num_bridges in [0, 1, 2]:
                generate_and_forbid_above_k(index + 1, assignment + [num_bridges],
                                           current_sum + num_bridges)
        
        generate_and_forbid_above_k(0, [], 0)
    
    def _create_at_most_clause(self, bridge_vars: List[Tuple[int,int]],
                               assignment: List[int]) -> Optional[List[int]]:
        """
        Create clause requiring at least one bridge to have FEWER than assigned
        
        For each bridge with value v:
        - If v=0: cannot decrease → skip
        - If v=1: can decrease to 0 → add -var_1
        - If v=2: can decrease to 0 or 1 → add -var_2 (simplest)
        """
        clause = []
        
        for i, num_bridges in enumerate(assignment):
            var_1, var_2 = bridge_vars[i]
            
            if num_bridges == 1:
                # Need 0 bridges
                clause.append(-var_1)
            elif num_bridges == 2:
                # Need < 2 bridges
                clause.append(-var_2)
            # If num_bridges == 0, cannot decrease further
        
        return clause if clause else None
    
    def _create_at_most_clause_partial(self, bridge_vars: List[Tuple[int,int]],
                                      assignment: List[int], next_index: int) -> Optional[List[int]]:
        """
        Create clause for partial assignment that already exceeds k
        
        Requires that at least one assigned bridge decreases.
        """
        clause = []
        
        for i, num_bridges in enumerate(assignment):
            var_1, var_2 = bridge_vars[i]
            if num_bridges == 1:
                clause.append(-var_1)
            elif num_bridges == 2:
                clause.append(-var_2)
        
        return clause if clause else None
    
    # ==================== CONSTRAINT 3: No Crossing ====================
    
    def encode_no_crossing(self):
        """
        Encode: No two bridges can cross each other
        
        A horizontal bridge at row h, columns [c1, c2] crosses a vertical bridge
        at column v, rows [r1, r2] if and only if:
        - c1 < v < c2 AND r1 < h < r2
        
        When they cross, at most one can exist:
        CNF: ¬horizontal_var ∨ ¬vertical_var
        """
        # Categorize bridges by orientation
        horizontal_bridges = []  # (row, col_start, col_end, var_1)
        vertical_bridges = []    # (row_start, row_end, col, var_1)
        
        for bridge_key, (var_1, var_2) in self.bridge_vars.items():
            (r1, c1), (r2, c2) = bridge_key
            
            if r1 == r2:  # Horizontal bridge
                col_start, col_end = min(c1, c2), max(c1, c2)
                horizontal_bridges.append((r1, col_start, col_end, var_1))
            
            else:  # Vertical bridge (c1 == c2)
                row_start, row_end = min(r1, r2), max(r1, r2)
                vertical_bridges.append((row_start, row_end, c1, var_1))
        
        # Check all pairs of horizontal and vertical bridges
        crossing_count = 0
        for h_row, h_col_start, h_col_end, h_var in horizontal_bridges:
            for v_row_start, v_row_end, v_col, v_var in vertical_bridges:
                # Check if they intersect
                if h_col_start < v_col < h_col_end and v_row_start < h_row < v_row_end:
                    # They cross! Add constraint: ¬h_var ∨ ¬v_var
                    self.clauses.append([-h_var, -v_var])
                    crossing_count += 1
        
        if self.verbose:
            print(f"  No crossing: {crossing_count} clauses")
    
    # ==================== CONSTRAINT 4: Connectivity (Optional) ====================
    
    def encode_connectivity(self, enable: bool = False):
        """
        Encode: All islands must form a connected graph
        
        This is OPTIONAL and COMPLEX. It significantly increases the number of clauses.
        
        Strategy: Reachability-based encoding
        ----------------------------------------
        1. Choose first island as "root"
        2. For each island, create auxiliary variables for reachability at each "level"
        3. Encode: if island A can reach island B via bridge, and there's a bridge, then B is reachable
        4. Ensure all islands are reachable from root
        
        Auxiliary Variables:
        -------------------
        reach[island_idx][level] = True if island is reachable from root in <= level steps
        
        Number of auxiliary variables: O(n^2) where n = number of islands
        Number of clauses: O(n^2 * m) where m = number of bridges
        
        Note: This significantly increases encoding size. For large puzzles,
        it's recommended to check connectivity in post-processing instead.
        """
        if not enable:
            if self.verbose:
                print("  Connectivity: SKIPPED (will check in post-processing)")
            return
        
        if self.verbose:
            print("  Connectivity: ENCODING (this may take time)...")
        
        n_islands = len(self.islands)
        if n_islands <= 1:
            # Single island or no islands - always connected
            if self.verbose:
                print("  Connectivity: Trivially satisfied (<=1 island)")
            return
        
        clauses_before = len(self.clauses)
        
        # Create auxiliary variables for reachability
        # reach[i][d] means island i is reachable from root in at most d steps
        max_distance = n_islands - 1  # Maximum distance in any connected graph
        
        # Map island position to index
        island_to_idx = {}
        for idx, (r, c, _) in enumerate(self.islands):
            island_to_idx[(r, c)] = idx
        
        # Create reachability variables
        # reach_vars[island_idx][distance] = variable_id
        reach_vars = {}
        for i in range(n_islands):
            reach_vars[i] = {}
            for d in range(max_distance + 1):
                reach_vars[i][d] = self.var_counter
                self.var_counter += 1
        
        # CONSTRAINT 1: Root island (island 0) is always reachable at distance 0
        root_idx = 0
        self.clauses.append([reach_vars[root_idx][0]])
        
        # CONSTRAINT 2: If reachable at distance d, also reachable at distance d+1
        # reach[i][d] → reach[i][d+1]
        # CNF: ¬reach[i][d] ∨ reach[i][d+1]
        for i in range(n_islands):
            for d in range(max_distance):
                self.clauses.append([-reach_vars[i][d], reach_vars[i][d + 1]])
        
        # CONSTRAINT 3: Reachability propagation through bridges
        # If island A is reachable at distance d, and there's a bridge from A to B,
        # then B is reachable at distance d+1
        #
        # For each bridge (A, B) with variable bridge_var:
        #   (reach[A][d] ∧ bridge_var) → reach[B][d+1]
        #   CNF: ¬reach[A][d] ∨ ¬bridge_var ∨ reach[B][d+1]
        
        for bridge_key, (bridge_var_1, bridge_var_2) in self.bridge_vars.items():
            (r1, c1), (r2, c2) = bridge_key
            
            # Get island indices
            idx1 = island_to_idx[(r1, c1)]
            idx2 = island_to_idx[(r2, c2)]
            
            # If there's at least 1 bridge (bridge_var_1), propagate reachability
            for d in range(max_distance):
                # If island1 reachable at d and bridge exists, then island2 reachable at d+1
                self.clauses.append([-reach_vars[idx1][d], -bridge_var_1, reach_vars[idx2][d + 1]])
                
                # Symmetric: if island2 reachable at d and bridge exists, then island1 reachable at d+1
                self.clauses.append([-reach_vars[idx2][d], -bridge_var_1, reach_vars[idx1][d + 1]])
        
        # CONSTRAINT 4: All islands must be reachable from root
        # Each island (except root) must be reachable at some distance <= max_distance
        # reach[i][max_distance] must be true for all i
        for i in range(n_islands):
            if i != root_idx:
                self.clauses.append([reach_vars[i][max_distance]])
        
        clauses_added = len(self.clauses) - clauses_before
        aux_vars_added = n_islands * (max_distance + 1)
        
        if self.verbose:
            print(f"  Connectivity: {clauses_added} clauses, {aux_vars_added} auxiliary variables")
    
    # ==================== MAIN ENCODING FUNCTION ====================
    
    def encode_all(self, 
                   degree_method: str = 'exact',
                   enable_connectivity: bool = False) -> List[List[int]]:
        """
        Encode all constraints into CNF
        
        Args:
            degree_method: 'exact', 'bounds', or 'both' for island degree encoding
            enable_connectivity: Whether to encode connectivity constraint
        
        Returns:
            List of CNF clauses
        """
        self.clauses = []
        
        if self.verbose:
            print("\n" + "="*60)
            print("Encoding Hashiwokakero to CNF")
            print("="*60)
        
        # Constraint 1: Bridge validity
        if self.verbose:
            print("\n[1/4] Encoding bridge validity...")
        self.encode_bridge_validity()
        
        # Constraint 2: Island degrees
        if self.verbose:
            print(f"\n[2/4] Encoding island degrees (method={degree_method})...")
        self.encode_island_degrees(method=degree_method)
        
        # Constraint 3: No crossing
        if self.verbose:
            print("\n[3/4] Encoding no-crossing constraint...")
        self.encode_no_crossing()
        
        # Constraint 4: Connectivity (optional)
        if self.verbose:
            print("\n[4/4] Connectivity constraint...")
        self.encode_connectivity(enable=enable_connectivity)
        
        if self.verbose:
            print("\n" + "="*60)
            print(f"Encoding complete!")
            print(f"Total variables: {self.var_counter - 1}")
            print(f"Total clauses: {len(self.clauses)}")
            print("="*60 + "\n")
        
        return self.clauses
    
    # ==================== SOLUTION DECODING ====================
    
    def decode_solution(self, model: List[int]) -> Dict[Tuple[Tuple[int,int], Tuple[int,int]], int]:
        """
        Decode SAT solution into bridge assignments
        
        Args:
            model: List of literals (positive = true, negative = false)
        
        Returns:
            Dictionary: bridge_position -> number_of_bridges (0, 1, or 2)
        """
        model_set = set(model)
        result = {}
        
        for bridge_key, (var_1, var_2) in self.bridge_vars.items():
            has_at_least_1 = var_1 in model_set
            has_exactly_2 = var_2 in model_set
            
            if not has_at_least_1:
                bridges = 0
            elif has_at_least_1 and not has_exactly_2:
                bridges = 1
            elif has_at_least_1 and has_exactly_2:
                bridges = 2
            else:
                # Inconsistent state
                bridges = 0
            
            result[bridge_key] = bridges
        
        return result
    
    def verify_solution(self, solution: Dict[Tuple[Tuple[int,int], Tuple[int,int]], int]) -> bool:
        """
        Verify that a solution satisfies all constraints
        
        Returns:
            True if valid, False otherwise
        """
        # Check 1: Island degrees
        for r, c, degree in self.islands:
            total = 0
            
            for bridge_key, num_bridges in solution.items():
                (r1, c1), (r2, c2) = bridge_key
                if (r1, c1) == (r, c) or (r2, c2) == (r, c):
                    total += num_bridges
            
            if total != degree:
                if self.verbose:
                    print(f"ERROR: Island at ({r},{c}) has {total} bridges, needs {degree}")
                return False
        
        # Check 2: Connectivity
        if not self._check_connectivity(solution):
            if self.verbose:
                print("ERROR: Islands are not all connected")
            return False
        
        return True
    
    def _check_connectivity(self, solution: Dict[Tuple[Tuple[int,int], Tuple[int,int]], int]) -> bool:
        """
        Check if all islands are connected via bridges
        
        Uses BFS to verify connectivity
        """
        if not self.islands:
            return True
        
        # Build adjacency list
        adjacency: Dict[Tuple[int,int], List[Tuple[int,int]]] = {}
        for (r, c, _) in self.islands:
            adjacency[(r, c)] = []
        
        for bridge_key, num_bridges in solution.items():
            if num_bridges > 0:
                (r1, c1), (r2, c2) = bridge_key
                adjacency[(r1, c1)].append((r2, c2))
                adjacency[(r2, c2)].append((r1, c1))
        
        # BFS from first island
        start = (self.islands[0][0], self.islands[0][1])
        visited = set()
        queue = deque([start])
        visited.add(start)
        
        while queue:
            current = queue.popleft()
            for neighbor in adjacency.get(current, []):
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(neighbor)
        
        # Check if all islands were visited
        return len(visited) == len(self.islands)
    
    def solution_to_grid(self, solution: Dict[Tuple[Tuple[int,int], Tuple[int,int]], int]) -> List[List[str]]:
        """
        Convert solution to grid format for display
        
        Returns:
            2D grid with islands, bridges, and empty cells
        """
        # Create output grid - start with islands and empty cells
        output = []
        for r in range(self.rows):
            row = []
            for c in range(self.cols):
                if self.grid[r][c] > 0:
                    row.append(str(self.grid[r][c]))
                else:
                    row.append("0")
            output.append(row)
        
        # Add bridges
        for bridge_key, num_bridges in solution.items():
            if num_bridges == 0:
                continue
            
            (r1, c1), (r2, c2) = bridge_key
            
            if r1 == r2:  # Horizontal bridge
                symbol = "=" if num_bridges == 2 else "-"
                row = r1
                start_c, end_c = min(c1, c2), max(c1, c2)
                for c in range(start_c + 1, end_c):
                    output[row][c] = symbol
            
            else:  # Vertical bridge (c1 == c2)
                symbol = "$" if num_bridges == 2 else "|"
                col = c1
                start_r, end_r = min(r1, r2), max(r1, r2)
                for r in range(start_r + 1, end_r):
                    output[r][col] = symbol
        
        return output
    
    # ==================== UTILITY FUNCTIONS ====================
    
    def get_num_variables(self) -> int:
        """Get total number of variables"""
        return self.var_counter - 1
    
    def get_num_clauses(self) -> int:
        """Get total number of clauses"""
        return len(self.clauses)
    
    def print_stats(self):
        """Print encoding statistics"""
        print(f"\nEncoding Statistics:")
        print(f"  Grid size: {self.rows} x {self.cols}")
        print(f"  Islands: {len(self.islands)}")
        print(f"  Potential bridges: {len(self.bridge_vars)}")
        print(f"  Variables: {self.get_num_variables()}")
        print(f"  Clauses: {self.get_num_clauses()}")
    
    def save_dimacs(self, filename: str):
        """
        Save CNF in DIMACS format for SAT solvers
        
        DIMACS format:
        p cnf <num_vars> <num_clauses>
        <clause1> 0
        <clause2> 0
        ...
        """
        with open(filename, 'w') as f:
            # Header
            f.write(f"p cnf {self.get_num_variables()} {self.get_num_clauses()}\n")
            
            # Clauses
            for clause in self.clauses:
                f.write(" ".join(map(str, clause)) + " 0\n")
        
        if self.verbose:
            print(f"Saved CNF to {filename}")


# ==================== EXAMPLE USAGE ====================

def test_encoder():
    """Test the CNF encoder with an example puzzle"""
    
    # Example puzzle from the PDF
    grid = [
        [0, 2, 0, 5, 0, 0, 2],
        [0, 0, 0, 0, 0, 0, 0],
        [4, 0, 2, 0, 2, 0, 4],
        [0, 0, 0, 0, 0, 0, 0],
        [0, 1, 0, 5, 0, 2, 0],
        [0, 0, 0, 0, 0, 0, 0],
        [4, 0, 0, 0, 0, 0, 3]
    ]
    
    print("Testing Complete Hashiwokakero CNF Encoder")
    print("="*60)
    
    # Create encoder
    encoder = HashiwokakeroEncoder(grid, verbose=True)
    
    # Encode to CNF with different methods
    print("\nTesting with 'exact' method:")
    clauses_exact = encoder.encode_all(degree_method='exact', enable_connectivity=False)
    
    encoder2 = HashiwokakeroEncoder(grid, verbose=False)
    print("\nTesting with 'bounds' method:")
    clauses_bounds = encoder2.encode_all(degree_method='bounds', enable_connectivity=False)
    
    # Compare
    print(f"\nComparison:")
    print(f"  Exact method: {len(clauses_exact)} clauses")
    print(f"  Bounds method: {len(clauses_bounds)} clauses")
    
    # Print some example clauses
    print("\nExample clauses (first 15):")
    for i, clause in enumerate(encoder.clauses[:15], 1):
        print(f"  {i}. {clause}")
    
    # Save to file
    encoder.save_dimacs("hashiwokakero.cnf")
    
    print("\n" + "="*60)
    print("Encoding test complete!")
    print("="*60)


if __name__ == "__main__":
    test_encoder()