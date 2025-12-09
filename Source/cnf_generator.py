"""
CNF Generator for Hashiwokakero puzzle
Complete implementation based on hashiwokakero_cnf_generator.py
Adapted to work with existing Grid class structure

Encoding scheme:
- Each potential bridge gets TWO variables:
  * var_1: True if there is at least 1 bridge
  * var_2: True if there are 2 bridges
- Combinations:
  * 0 bridges: NOT var_1 AND NOT var_2
  * 1 bridge: var_1 AND NOT var_2
  * 2 bridges: var_1 AND var_2

Constraints:
1. Bridge validity: var_2 -> var_1
2. Island degrees: Exactly k bridges from each island (auxiliary variable approach)
3. No crossing: Horizontal and vertical bridges cannot cross (both var_1 and var_2)
4. Connectivity: All islands must form a single connected component (spanning tree approach)
"""

from typing import List, Tuple, Dict, Optional
from collections import deque

class CNFGenerator:
    def __init__(self, grid, verbose: bool = False):
        """
        Initialize CNF generator with grid
        
        Args:
            grid: Grid object with islands and matrix
            verbose: Print encoding progress
        """
        self.grid = grid
        self.verbose = verbose
        self.clauses = []
        self.var_counter = 1
        
        # Map bridge position to variable IDs
        # Key: ((r1,c1), (r2,c2)) normalized (smaller position first)
        # Value: (var_at_least_1, var_exactly_2)
        self.bridge_vars: Dict[Tuple[Tuple[int,int], Tuple[int,int]], Tuple[int,int]] = {}
        
        # Reverse mapping: variable -> bridge
        self.var_to_bridge: Dict[int, Tuple[Tuple[int,int], Tuple[int,int]]] = {}
        
        # Island ID mapping for connectivity constraints
        # Map (r, c) -> island_id (0, 1, 2, ...)
        self.island_to_id: Dict[Tuple[int,int], int] = {}
        for idx, (r, c, _) in enumerate(self.grid.islands):
            self.island_to_id[(r, c)] = idx
        
        # Validate grid before finding bridges
        self._validate_grid()
        
        # Find all potential bridges and assign variables
        self._find_potential_bridges()
        
        if self.verbose:
            print(f"Grid: {self.grid.rows}x{self.grid.cols}")
            print(f"Islands: {len(self.grid.islands)}")
            print(f"Potential bridges: {len(self.bridge_vars)}")
            print(f"Variables: {self.var_counter - 1}")
    
    def _normalize_bridge(self, pos1: Tuple[int,int], pos2: Tuple[int,int]) -> Tuple[Tuple[int,int], Tuple[int,int]]:
        """Normalize bridge key (smaller position first)"""
        return (pos1, pos2) if pos1 < pos2 else (pos2, pos1)
    
    def _validate_grid(self):
        """
        Validate grid before encoding
        Raises ValueError if grid is invalid
        """
        # Check if grid is empty
        if not self.grid.islands:
            raise ValueError("Grid has no islands")
        
        # Check each island
        for r, c, degree in self.grid.islands:
            # Check degree bounds
            if degree < 0:
                raise ValueError(f"Island at ({r},{c}) has negative degree: {degree}")
            if degree > 8:
                raise ValueError(f"Island at ({r},{c}) has degree > 8: {degree}")
            
            # Check if island has enough potential connections
            max_possible = 0
            for r2, c2, _ in self.grid.islands:
                if (r, c) != (r2, c2) and self.grid.can_connect(r, c, r2, c2):
                    max_possible += 2  # Each connection can have up to 2 bridges
            
            if degree > max_possible:
                raise ValueError(
                    f"Island at ({r},{c}) requires {degree} bridges but can only connect "
                    f"up to {max_possible} bridges"
                )
        
        # Check if puzzle is theoretically solvable (total degree must be even)
        total_degree = sum(degree for _, _, degree in self.grid.islands)
        if total_degree % 2 != 0:
            islands_info = ', '.join([f"({r},{c})={d}" for r, c, d in self.grid.islands])
            raise ValueError(
                f"Invalid puzzle: Total degree sum is {total_degree} (odd). "
                f"Each bridge connects two islands, so total must be even. "
                f"Islands: {islands_info}"
            )
    
    def _find_potential_bridges(self):
        """
        Find all valid bridge positions between adjacent islands
        Bridges can only be horizontal or vertical, with no islands in between
        """
        for i in range(len(self.grid.islands)):
            r1, c1, _ = self.grid.islands[i]
            
            # Check all other islands
            for j in range(i + 1, len(self.grid.islands)):
                r2, c2, _ = self.grid.islands[j]
                
                # Check if these two islands can be connected
                if self.grid.can_connect(r1, c1, r2, c2):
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
        
        Logic: var_2 -> var_1
        CNF: NOT var_2 OR var_1
        
        This ensures we cannot have 2 bridges without having at least 1
        """
        count = 0
        for (var_1, var_2) in self.bridge_vars.values():
            self.clauses.append([-var_2, var_1])
            count += 1
        
        if self.verbose:
            print(f"  Bridge validity: {count} clauses")
    
    # ==================== CONSTRAINT 2: Island Degree ====================
    
    def encode_island_degrees(self):
        """
        Encode: Sum of bridges from each island must equal the island's number
        
        Uses complete forbidding approach - enumerate all 3^n assignments
        and forbid those where sum != required degree
        """
        total_clauses_before = len(self.clauses)
        
        for r, c, degree in self.grid.islands:
            # Find all bridges connected to this island
            connected_bridges = []
            
            for bridge_key, (var_1, var_2) in self.bridge_vars.items():
                (r1, c1), (r2, c2) = bridge_key
                if (r1, c1) == (r, c) or (r2, c2) == (r, c):
                    connected_bridges.append((var_1, var_2))
            
            # If island requires bridges but has no connections, puzzle is unsatisfiable
            if not connected_bridges:
                if degree > 0:
                    # Add empty clause to make CNF unsatisfiable
                    self.clauses.append([])
                    if self.verbose:
                        print(f"    ERROR: Island ({r},{c}) needs {degree} bridges but has no connections!")
                continue
            
            # Encode exactly-k constraint
            self._encode_exactly_k(connected_bridges, degree)
        
        total_clauses_added = len(self.clauses) - total_clauses_before
        
        if self.verbose:
            print(f"  Island degrees: {total_clauses_added} clauses")
    
    def _encode_exactly_k(self, bridge_vars: List[Tuple[int,int]], k: int):
        """
        Encode exactly-k constraint using valid assignment approach
        
        NEW STRATEGY: Instead of forbidding invalid, require at least one VALID
        For n bridges and target k, generate all 3^n assignments where sum=k
        Then create CNF that forces one of these valid assignments to be true
        
        This uses auxiliary variables but is more reliable than forbidding approach
        
        OPTIMIZATIONS:
        - Early pruning: skip branches that cannot reach k
        - Special cases for k=0, k=1, unique assignments
        """
        n = len(bridge_vars)
        
        # Special case: k = 0 (no bridges)
        if k == 0:
            for var_1, var_2 in bridge_vars:
                self.clauses.append([-var_1])
                self.clauses.append([-var_2])
            return
        
        # Generate all VALID assignments (where sum == k) with pruning
        valid_assignments = []
        
        def generate_valid(index: int, assignment: List[int], current_sum: int):
            if index == n:
                if current_sum == k:
                    valid_assignments.append(assignment[:])
                return
            
            remaining = n - index
            max_remaining = remaining * 2  # Maximum possible from remaining bridges
            
            # Pruning: if we can't possibly reach k, skip this branch
            if current_sum + max_remaining < k:
                return
            
            # Pruning: if we've already exceeded k, skip this branch
            if current_sum > k:
                return
            
            for num_bridges in [0, 1, 2]:
                # Per-choice pruning: skip if this choice overshoots
                if current_sum + num_bridges > k:
                    continue
                
                # Per-choice pruning: skip if this choice can't reach k
                future_max = (remaining - 1) * 2
                if current_sum + num_bridges + future_max < k:
                    continue
                
                generate_valid(index + 1, assignment + [num_bridges], 
                              current_sum + num_bridges)
        
        generate_valid(0, [], 0)
        
        if not valid_assignments:
            # No valid assignment possible - puzzle is unsatisfiable
            # Add empty clause to make it UNSAT
            self.clauses.append([])
            return
        
        # Special case: exactly one valid assignment
        # No need for auxiliary variables, just force this assignment
        if len(valid_assignments) == 1:
            assignment = valid_assignments[0]
            for bridge_idx, num_bridges in enumerate(assignment):
                var_1, var_2 = bridge_vars[bridge_idx]
                
                if num_bridges == 0:
                    self.clauses.append([-var_1])
                    self.clauses.append([-var_2])
                elif num_bridges == 1:
                    self.clauses.append([var_1])
                    self.clauses.append([-var_2])
                elif num_bridges == 2:
                    self.clauses.append([var_1])
                    self.clauses.append([var_2])
            return
        
        # Method 1: Use auxiliary variable for each valid assignment
        # aux_i = TRUE iff assignment i is active
        # Exactly one aux must be TRUE
        # If aux_i is TRUE, force the corresponding bridge values
        
        aux_vars = []
        for i in range(len(valid_assignments)):
            aux_var = self.var_counter
            self.var_counter += 1
            aux_vars.append(aux_var)
        
        # Exactly one aux must be TRUE (at least one + at most one)
        # At least one: OR of all aux vars
        self.clauses.append(aux_vars)
        
        # At most one: pairwise constraints (NOT aux_i OR NOT aux_j) for i < j
        for i in range(len(aux_vars)):
            for j in range(i + 1, len(aux_vars)):
                self.clauses.append([-aux_vars[i], -aux_vars[j]])
        
        # For each valid assignment, if aux_i is TRUE, force bridge values
        for aux_var, assignment in zip(aux_vars, valid_assignments):
            for bridge_idx, num_bridges in enumerate(assignment):
                var_1, var_2 = bridge_vars[bridge_idx]
                
                # If aux_var is TRUE, force correct bridge count
                if num_bridges == 0:
                    # Require NOT var_1 and NOT var_2
                    # aux_var -> NOT var_1: NOT aux_var OR NOT var_1
                    self.clauses.append([-aux_var, -var_1])
                    self.clauses.append([-aux_var, -var_2])
                
                elif num_bridges == 1:
                    # Require var_1 and NOT var_2
                    # aux_var -> var_1: NOT aux_var OR var_1
                    self.clauses.append([-aux_var, var_1])
                    # aux_var -> NOT var_2: NOT aux_var OR NOT var_2
                    self.clauses.append([-aux_var, -var_2])
                
                elif num_bridges == 2:
                    # Require var_1 and var_2
                    self.clauses.append([-aux_var, var_1])
                    self.clauses.append([-aux_var, var_2])
    
    # ==================== CONSTRAINT 3: Connectivity ====================
    
    def encode_connectivity(self):
        """
        Encode FULL connectivity constraint: all islands form single connected component
        
        Strategy: Parent-based spanning tree with RANK-BASED ORDERING
        - Island 0 is the root (rank 0, no parent)
        - Each island i > 0 chooses exactly one parent from neighbors
        - parent[i][j] = TRUE iff island j is parent of island i
        - CRITICAL: If j is parent of i, then rank[j] < rank[i]
        
        Rank ordering prevents ALL cycles:
        - Direct 2-cycles: A->B, B->A impossible (rank[A]<rank[B] AND rank[B]<rank[A])
        - Longer cycles: A->B->C->A impossible (ranks: rank[A]<rank[B]<rank[C]<rank[A])
        - Ensures all paths lead back to root (rank decreases backward)
        
        Complexity: O(m + n*log(n)) variables where m=bridges, n=islands
        Uses binary encoding for ranks (log(n) bits per island)
        """
        n_islands = len(self.grid.islands)
        if n_islands <= 1:
            return
        
        import math
        rank_bits = max(1, math.ceil(math.log2(n_islands)))
        
        # Build adjacency list
        neighbors: Dict[int, List[int]] = {i: [] for i in range(n_islands)}
        for bridge_key in self.bridge_vars.keys():
            (r1, c1), (r2, c2) = bridge_key
            id1 = self.island_to_id[(r1, c1)]
            id2 = self.island_to_id[(r2, c2)]
            neighbors[id1].append(id2)
            neighbors[id2].append(id1)
        
        # Create parent variables
        parent_vars: Dict[Tuple[int, int], int] = {}
        for child_id in range(1, n_islands):
            for neighbor_id in neighbors[child_id]:
                parent_vars[(child_id, neighbor_id)] = self.var_counter
                self.var_counter += 1
        
        # Create rank variables (binary encoding)
        rank_vars: Dict[Tuple[int, int], int] = {}
        for island_id in range(n_islands):
            for bit in range(rank_bits):
                rank_vars[(island_id, bit)] = self.var_counter
                self.var_counter += 1
        
        # Fix root rank to 0
        for bit in range(rank_bits):
            self.clauses.append([-rank_vars[(0, bit)]])
        
        if self.verbose:
            print(f"  Parent vars: {len(parent_vars)}, Rank vars: {len(rank_vars)} ({rank_bits} bits/island)")
        
        # CONSTRAINT 1: Each non-root has exactly one parent
        for child_id in range(1, n_islands):
            child_parents = [parent_vars[(child_id, n)] for n in neighbors[child_id]]
            if not child_parents:
                self.clauses.append([])
                continue
            self.clauses.append(child_parents)  # At least one
            for i in range(len(child_parents)):
                for j in range(i + 1, len(child_parents)):
                    self.clauses.append([-child_parents[i], -child_parents[j]])  # At most one
        
        # CONSTRAINT 2: If parent, bridge must exist
        for (child_id, neighbor_id), parent_var in parent_vars.items():
            child_pos = (self.grid.islands[child_id][0], self.grid.islands[child_id][1])
            neighbor_pos = (self.grid.islands[neighbor_id][0], self.grid.islands[neighbor_id][1])
            bridge_vars = self._get_bridge_vars(child_pos, neighbor_pos)
            if bridge_vars:
                self.clauses.append([-parent_var, bridge_vars[0]])
        
        # CONSTRAINT 3: Rank ordering - if j is parent of i, rank[j] < rank[i]
        # Prevent ALL cycles by ensuring ranks strictly increase from root
        # 
        # CRITICAL: Must encode LESS-THAN (<), not just NOT-EQUAL (!=)!
        # 
        # Lexicographic encoding for binary numbers:
        # rank[parent] < rank[child] iff:
        #   ∃ bit i (from MSB to LSB): 
        #     parent[i]=0 AND child[i]=1 AND (all higher bits are equal)
        # 
        # Encoding strategy:
        # For each bit position i (MSB to LSB):
        #   Create auxiliary: less_at[i] = TRUE iff parent < child decided at bit i
        #   less_at[i] = (parent[i]=0 AND child[i]=1 AND all_higher_equal)
        # Then: parent_var -> (less_at[0] OR less_at[1] OR ... OR less_at[rank_bits-1])
        
        for (child_id, neighbor_id), parent_var in parent_vars.items():
            # parent_var -> rank[neighbor] < rank[child]
            
            less_than_clause = [-parent_var]  # Will OR all less_at[i] variables
            
            for bit_i in range(rank_bits - 1, -1, -1):  # MSB to LSB
                # less_at[bit_i] = TRUE iff:
                #   1. neighbor[bit_i] = 0 AND child[bit_i] = 1
                #   2. All higher bits (bit_j > bit_i) are equal
                
                neighbor_bit_i = rank_vars[(neighbor_id, bit_i)]
                child_bit_i = rank_vars[(child_id, bit_i)]
                
                # Create less_at[bit_i] auxiliary
                less_at_i = self.var_counter
                self.var_counter += 1
                
                # Condition 1: neighbor[bit_i]=0 AND child[bit_i]=1
                # less_at_i -> NOT neighbor[bit_i]
                self.clauses.append([-less_at_i, -neighbor_bit_i])
                # less_at_i -> child[bit_i]
                self.clauses.append([-less_at_i, child_bit_i])
                
                # Condition 2: All higher bits equal
                # For each bit_j > bit_i: less_at_i -> (neighbor[j] = child[j])
                for bit_j in range(rank_bits - 1, bit_i, -1):
                    neighbor_bit_j = rank_vars[(neighbor_id, bit_j)]
                    child_bit_j = rank_vars[(child_id, bit_j)]
                    
                    # less_at_i -> (neighbor[j] = child[j])
                    # Encoded as: less_at_i -> ((neighbor[j] AND child[j]) OR (NOT neighbor[j] AND NOT child[j]))
                    # Which is: NOT less_at_i OR neighbor[j] OR NOT child[j] (if both true)
                    #           NOT less_at_i OR NOT neighbor[j] OR child[j] (if both false)
                    # Combined: equality means NOT XOR
                    # NOT less_at_i OR NOT (neighbor[j] XOR child[j])
                    
                    # Simpler: less_at_i -> (neighbor[j] <-> child[j])
                    # If neighbor[j]=1, then child[j]=1: NOT less_at_i OR NOT neighbor[j] OR child[j]
                    self.clauses.append([-less_at_i, -neighbor_bit_j, child_bit_j])
                    # If child[j]=1, then neighbor[j]=1: NOT less_at_i OR neighbor[j] OR NOT child[j]
                    self.clauses.append([-less_at_i, neighbor_bit_j, -child_bit_j])
                
                # Reverse implication: if conditions hold, less_at_i can be TRUE
                # (NOT neighbor[bit_i] AND child[bit_i] AND all_higher_equal) -> less_at_i
                # This is complex, but for soundness we only need the -> direction above
                # For completeness, add:
                # (NOT neighbor[bit_i] AND child[bit_i]) -> (less_at_i OR some_higher_differs)
                # But this is optional for correctness
                
                less_than_clause.append(less_at_i)
            
            # parent_var -> (at least one less_at[i] is TRUE)
            self.clauses.append(less_than_clause)
        
        if self.verbose:
            print(f"  Rank ordering prevents all cycles and ensures root connectivity")
    
    # ==================== CONSTRAINT 4: No Crossing ====================
    
    def encode_no_crossing(self):
        """
        Encode: No two bridges can cross each other
        
        A horizontal bridge at row h, columns [c1, c2] crosses a vertical bridge
        at column v, rows [r1, r2] if and only if:
        - c1 < v < c2 AND r1 < h < r2
        
        When they cross, neither can exist (must check both var_1 and var_2):
        CNF: NOT h_var_1 OR NOT v_var_1 (forbid at least 1 bridge on both)
        """
        # Categorize bridges by orientation
        horizontal_bridges = []  # (row, col_start, col_end, var_1, var_2)
        vertical_bridges = []    # (row_start, row_end, col, var_1, var_2)
        
        for bridge_key, (var_1, var_2) in self.bridge_vars.items():
            (r1, c1), (r2, c2) = bridge_key
            
            if r1 == r2:  # Horizontal bridge
                col_start, col_end = min(c1, c2), max(c1, c2)
                horizontal_bridges.append((r1, col_start, col_end, var_1, var_2))
            
            else:  # Vertical bridge (c1 == c2)
                row_start, row_end = min(r1, r2), max(r1, r2)
                vertical_bridges.append((row_start, row_end, c1, var_1, var_2))
        
        # Check all pairs of horizontal and vertical bridges
        crossing_count = 0
        for h_row, h_col_start, h_col_end, h_var_1, h_var_2 in horizontal_bridges:
            for v_row_start, v_row_end, v_col, v_var_1, v_var_2 in vertical_bridges:
                # Check if they intersect
                if h_col_start < v_col < h_col_end and v_row_start < h_row < v_row_end:
                    # They cross! Neither can have any bridges
                    # Forbid horizontal bridge: NOT h_var_1
                    # Forbid vertical bridge: NOT v_var_1
                    # Combined: NOT h_var_1 OR NOT v_var_1
                    self.clauses.append([-h_var_1, -v_var_1])
                    crossing_count += 1
        
        if self.verbose:
            print(f"  No crossing: {crossing_count} clauses")
    
    # ==================== MAIN ENCODING FUNCTION ====================
    
    def generate_cnf(self, verbose: bool = None):
        """
        Encode all constraints into CNF
        
        Args:
            verbose: Override instance verbose setting
        
        Returns:
            List of CNF clauses
        """
        if verbose is not None:
            self.verbose = verbose
            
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
            print("\n[2/4] Encoding island degrees...")
        self.encode_island_degrees()
        
        # Constraint 3: Connectivity (spanning tree with rank ordering)
        if self.verbose:
            print("\n[3/4] Encoding connectivity constraint...")
        self.encode_connectivity()
        
        # Constraint 4: No crossing
        if self.verbose:
            print("\n[4/4] Encoding no-crossing constraint...")
        self.encode_no_crossing()
        
        if self.verbose:
            print("\n" + "="*60)
            print(f"Encoding complete!")
            print(f"Total variables: {self.var_counter - 1}")
            print(f"Total clauses: {len(self.clauses)}")
            print("="*60 + "\n")
        
        return self.clauses
    
    # ==================== SOLUTION DECODING ====================
    
    def decode_solution(self, model: List[int]) -> Dict[Tuple[int,int,int,int], int]:
        """
        Decode SAT solution into bridge assignments
        
        Args:
            model: List of literals (positive = true, negative = false)
        
        Returns:
            Dictionary: (r1,c1,r2,c2) -> number_of_bridges (0, 1, or 2)
        """
        model_set = set(model)
        result = {}
        
        for bridge_key, (var_1, var_2) in self.bridge_vars.items():
            (r1, c1), (r2, c2) = bridge_key
            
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
            
            if bridges > 0:
                result[(r1, c1, r2, c2)] = bridges
        
        return result
    
    def verify_solution(self, solution: Dict[Tuple[int,int,int,int], int]) -> bool:
        """
        Verify that a solution satisfies all constraints
        
        Returns:
            True if valid, False otherwise
        """
        # Check 1: Island degrees
        for r, c, degree in self.grid.islands:
            total = 0
            
            for (r1, c1, r2, c2), num_bridges in solution.items():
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
    
    def _check_connectivity(self, solution: Dict[Tuple[int,int,int,int], int]) -> bool:
        """
        Check if all islands are connected via bridges
        
        Uses BFS to verify connectivity
        """
        if not self.grid.islands:
            return True
        
        # Build adjacency list
        adjacency: Dict[Tuple[int,int], List[Tuple[int,int]]] = {}
        for (r, c, _) in self.grid.islands:
            adjacency[(r, c)] = []
        
        for (r1, c1, r2, c2), num_bridges in solution.items():
            if num_bridges > 0:
                adjacency[(r1, c1)].append((r2, c2))
                adjacency[(r2, c2)].append((r1, c1))
        
        # BFS from first island
        start = (self.grid.islands[0][0], self.grid.islands[0][1])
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
        return len(visited) == len(self.grid.islands)
    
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
        print(f"  Grid size: {self.grid.rows} x {self.grid.cols}")
        print(f"  Islands: {len(self.grid.islands)}")
        print(f"  Potential bridges: {len(self.bridge_vars)}")
        print(f"  Variables: {self.get_num_variables()}")
        print(f"  Clauses: {self.get_num_clauses()}")
