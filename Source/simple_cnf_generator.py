"""
Simplified CNF Generator for A* SAT Solver - OPTIMIZED VERSION

DESIGN PHILOSOPHY:
- Use 2 variables per bridge (like full CNF): b_0, b_1
  - b_0 = true means at least 1 bridge
  - b_1 = true means 2 bridges
  - count = 0: ¬b_0
  - count = 1: b_0 ∧ ¬b_1
  - count = 2: b_1
  
- No auxiliary variables for degree constraints - use direct clauses
- Simple no-crossing encoding
- No connectivity encoding (checked post-solve)

Variables: num_bridges × 2 (typically 30 bridges → 60 vars)
"""

from typing import List, Tuple, Dict
from grid_utils import Grid


class SimpleCNFGenerator:
    def __init__(self, grid: Grid):
        self.grid = grid
        self.clauses = []
        self.var_counter = 1
        
        # Bridge variables: {(r1,c1,r2,c2): (var_b0, var_b1)}
        # b_0 = at least 1 bridge, b_1 = 2 bridges
        self.bridge_vars = {}
        
        # Reverse mapping for decoding
        self.var_to_bridge = {}
        
        # Find all valid bridge positions
        self._find_bridges()
    
    def _find_bridges(self):
        """Find all valid bridge positions and create 2 variables per bridge"""
        islands = self.grid.islands
        
        for i in range(len(islands)):
            r1, c1, v1 = islands[i]
            
            for j in range(i + 1, len(islands)):
                r2, c2, v2 = islands[j]
                
                # Check if can connect
                if self.grid.can_connect(r1, c1, r2, c2):
                    # Create 2 variables: b_0 (at least 1), b_1 (exactly 2)
                    var_b0 = self.var_counter
                    self.var_counter += 1
                    var_b1 = self.var_counter
                    self.var_counter += 1
                    
                    bridge_key = (r1, c1, r2, c2)
                    self.bridge_vars[bridge_key] = (var_b0, var_b1)
                    
                    # Reverse mapping
                    self.var_to_bridge[var_b0] = (bridge_key, 0)
                    self.var_to_bridge[var_b1] = (bridge_key, 1)
                    
                    # Constraint: b_1 → b_0 (if 2 bridges, then at least 1)
                    self.clauses.append([-var_b1, var_b0])
    
    def _encode_island_degrees(self):
        """
        Each island must have exactly required degree
        
        DIRECT ENCODING without helper variables:
        For each valid assignment, create a clause
        """
        for r, c, target_degree in self.grid.islands:
            # Find all bridges connected to this island
            bridges_for_island = []
            
            for bridge_key, (var_b0, var_b1) in self.bridge_vars.items():
                r1, c1, r2, c2 = bridge_key
                if (r1, c1) == (r, c) or (r2, c2) == (r, c):
                    bridges_for_island.append((var_b0, var_b1))
            
            # Encode sum constraint directly
            self._encode_degree_direct(bridges_for_island, target_degree)
    
    def _encode_degree_direct(self, bridges, target):
        """
        Direct encoding: sum of bridge counts = target
        
        Each bridge contributes:
        - 0 if ¬b_0
        - 1 if b_0 ∧ ¬b_1
        - 2 if b_1
        
        Method: For small n, enumerate valid assignments
        """
        n = len(bridges)
        
        if n == 0:
            if target != 0:
                self.clauses.append([])  # UNSAT
            return
        
        # For large islands, use weighted sum approach (still no aux vars)
        if n > 6:
            # Skip for now - will rely on retry loop
            return
        
        # Enumerate all valid assignments
        valid_assignments = []
        
        for mask in range(1 << (2 * n)):  # 2 bits per bridge
            total = 0
            literals = []
            
            for i in range(n):
                var_b0, var_b1 = bridges[i]
                
                # Extract 2 bits for this bridge
                bit0 = (mask >> (2*i)) & 1      # b_0
                bit1 = (mask >> (2*i + 1)) & 1  # b_1
                
                # Check validity: b_1 → b_0
                if bit1 and not bit0:
                    break  # Invalid assignment
                
                # Calculate contribution
                if not bit0:
                    count = 0
                    literals.append(-var_b0)
                elif not bit1:
                    count = 1
                    literals.append(var_b0)
                    literals.append(-var_b1)
                else:
                    count = 2
                    literals.append(var_b1)
                
                total += count
            else:
                # Valid assignment
                if total == target:
                    valid_assignments.append(literals)
        
        if not valid_assignments:
            return  # Let SAT solver handle UNSAT
        
        # Add CNF: at least one valid assignment must be true
        # (a1 ∧ a2) ∨ (b1 ∧ b2) = CNF
        # For small number of assignments, convert using Tseitin
        
        if len(valid_assignments) == 1:
            # Only one valid assignment - add as unit clauses
            for lit in valid_assignments[0]:
                self.clauses.append([lit])
        elif len(valid_assignments) <= 20:
            # Use auxiliary variable per assignment (limited)
            aux_vars = []
            for assignment in valid_assignments:
                aux = self.var_counter
                self.var_counter += 1
                aux_vars.append(aux)
                
                # aux → assignment
                for lit in assignment:
                    self.clauses.append([-aux, lit])
            
            # At least one aux must be true
            self.clauses.append(aux_vars)
        else:
            # Too many - use subset or approximation
            aux_vars = []
            for assignment in valid_assignments[:20]:  # Limit to 20
                aux = self.var_counter
                self.var_counter += 1
                aux_vars.append(aux)
                
                for lit in assignment:
                    self.clauses.append([-aux, lit])
            
            self.clauses.append(aux_vars)
    
    def _encode_no_crossing(self):
        """
        No two bridges can cross
        
        If bridge A and B cross, then NOT (A has bridges AND B has bridges)
        → ¬b_a0 ∨ ¬b_b0
        """
        bridge_list = list(self.bridge_vars.keys())
        
        for i in range(len(bridge_list)):
            r1a, c1a, r2a, c2a = bridge_list[i]
            var_a0, var_a1 = self.bridge_vars[bridge_list[i]]
            
            for j in range(i + 1, len(bridge_list)):
                r1b, c1b, r2b, c2b = bridge_list[j]
                var_b0, var_b1 = self.bridge_vars[bridge_list[j]]
                
                if self.grid.bridges_cross(r1a, c1a, r2a, c2a, r1b, c1b, r2b, c2b):
                    # At least one must have 0 bridges
                    # ¬b_a0 ∨ ¬b_b0
                    self.clauses.append([-var_a0, -var_b0])
    
    def generate_cnf(self):
        """Generate simplified CNF encoding"""
        print("\n" + "="*60)
        print("Generating OPTIMIZED Simplified CNF for A* SAT Solver")
        print("="*60)
        
        # Constraint 1: Bridge validity (b_1 → b_0) - already encoded in _find_bridges
        
        # Constraint 2: Island degrees
        print("[1/2] Encoding island degrees...")
        self._encode_island_degrees()
        
        # Constraint 3: No crossing
        print("[2/2] Encoding no-crossing...")
        self._encode_no_crossing()
        
        bridge_vars_count = len(self.bridge_vars) * 2
        aux_vars_count = (self.var_counter - 1) - bridge_vars_count
        
        print("\n" + "="*60)
        print(f"Optimized Simplified CNF Statistics:")
        print(f"  Bridges: {len(self.bridge_vars)}")
        print(f"  Bridge variables: {bridge_vars_count} (2 per bridge)")
        print(f"  Auxiliary variables: {aux_vars_count}")
        print(f"  Total variables: {self.var_counter - 1}")
        print(f"  Total clauses: {len(self.clauses)}")
        print(f"  Avg clause length: {sum(len(c) for c in self.clauses) / max(len(self.clauses), 1):.1f}")
        print("="*60 + "\n")
        
        return self.clauses
    
    def decode_solution(self, model: List[int]) -> Dict[Tuple[int,int,int,int], int]:
        """Decode SAT model to bridge assignments"""
        true_vars = set()
        for lit in model:
            if lit > 0:
                true_vars.add(lit)
        
        bridges = {}
        
        for bridge_key, (var_b0, var_b1) in self.bridge_vars.items():
            if var_b1 in true_vars:
                bridges[bridge_key] = 2
            elif var_b0 in true_vars:
                bridges[bridge_key] = 1
            # else: count = 0, don't add to dict
        
        return bridges
    
    def verify_solution(self, bridges: Dict[Tuple[int,int,int,int], int]) -> bool:
        """
        Verify that solution is valid
        
        Args:
            bridges: Dictionary {(r1,c1,r2,c2): count}
        
        Returns:
            True if valid, False otherwise
        """
        # Check 1: Island degrees
        for r, c, degree in self.grid.islands:
            total = 0
            for (r1, c1, r2, c2), count in bridges.items():
                if (r1, c1) == (r, c) or (r2, c2) == (r, c):
                    total += count
            
            if total != degree:
                return False
        
        # Check 2: No crossing
        bridge_list = list(bridges.keys())
        for i in range(len(bridge_list)):
            for j in range(i + 1, len(bridge_list)):
                r1, c1, r2, c2 = bridge_list[i]
                r3, c3, r4, c4 = bridge_list[j]
                if self.grid.bridges_cross(r1, c1, r2, c2, r3, c3, r4, c4):
                    return False
        
        # Check 3: Connectivity
        island_coords = [(r, c) for r, c, _ in self.grid.islands]
        from grid_utils import is_connected
        if not is_connected(island_coords, bridges):
            return False
        
        return True
