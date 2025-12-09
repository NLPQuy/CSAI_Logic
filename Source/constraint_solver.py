"""
Constraint-based Backtracking Solver for Hashiwokakero
Uses constraint propagation and forward checking (not actual PySAT library)
"""

from grid_utils import Grid, is_connected
import time


class ConstraintSolver:
    def __init__(self, grid):
        """Initialize solver with grid"""
        self.grid = grid
        self.islands = [(r, c, v) for r, c, v in grid.islands]
        self.possible_bridges = self._get_possible_bridges()
        self.iterations = 0
    
    def _get_possible_bridges(self):
        """Get all possible bridges"""
        bridges = []
        for i, (r1, c1, _) in enumerate(self.islands):
            neighbors = self.grid.get_neighbors(r1, c1)
            for r2, c2 in neighbors:
                # Only add once
                island_idx2 = next((j for j, (r, c, _) in enumerate(self.islands) if r == r2 and c == c2), -1)
                if island_idx2 > i:
                    bridges.append((r1, c1, r2, c2))
        return bridges
    
    def _get_bridge_count(self, bridges, r, c):
        """Count bridges for island at (r,c)"""
        count = 0
        for (r1, c1, r2, c2), bridge_count in bridges.items():
            if (r1, c1) == (r, c) or (r2, c2) == (r, c):
                count += bridge_count
        return count
    
    def _can_reach_target(self, bridges, r, c, target):
        """Check if island can still reach target (with neighbor capacity check)"""
        current = self._get_bridge_count(bridges, r, c)
        if current > target:
            return False
        
        deficit = target - current
        if deficit == 0:
            return True
        
        neighbors = self.grid.get_neighbors(r, c)
        max_additional = 0
        
        for nr, nc in neighbors:
            # Find neighbor's target value
            neighbor_target = None
            for r_i, c_i, target_i in self.islands:
                if (r_i, c_i) == (nr, nc):
                    neighbor_target = target_i
                    break
            
            if neighbor_target is None:
                continue
            
            # Get current neighbor bridge count
            neighbor_current = self._get_bridge_count(bridges, nr, nc)
            neighbor_remaining = neighbor_target - neighbor_current
            
            # Find bridge between this island and neighbor
            for (r1, c1, r2, c2) in self.possible_bridges:
                if ((r1, c1) == (r, c) and (r2, c2) == (nr, nc)) or \
                   ((r2, c2) == (r, c) and (r1, c1) == (nr, nc)):
                    current_bridge = bridges.get((r1, c1, r2, c2), 0)
                    # Can add at most min(2-current, neighbor_remaining)
                    can_add = min(2 - current_bridge, neighbor_remaining)
                    max_additional += can_add
                    break
        
        return current + max_additional >= target
    
    def _check_bridge_crosses(self, bridge_key, bridges):
        """Check if new bridge crosses any existing bridge (incremental)"""
        r1, c1, r2, c2 = bridge_key
        for existing_key, count in bridges.items():
            if count > 0 and existing_key != bridge_key:
                r3, c3, r4, c4 = existing_key
                if self.grid.bridges_cross(r1, c1, r2, c2, r3, c3, r4, c4):
                    return True
        return False
    
    def _is_valid_partial(self, bridges):
        """Check if partial solution is valid"""
        # Forward checking
        for r, c, target_value in self.islands:
            if not self._can_reach_target(bridges, r, c, target_value):
                return False
        
        return True
    
    def _detect_forced_moves(self, bridges):
        """Detect bridges that must be assigned (forced by constraints)"""
        forced = {}
        
        for r, c, target in self.islands:
            current = self._get_bridge_count(bridges, r, c)
            deficit = target - current
            
            if deficit <= 0:
                continue
            
            # Find available bridges for this island
            available = []
            for nr, nc in self.grid.get_neighbors(r, c):
                for (r1, c1, r2, c2) in self.possible_bridges:
                    if ((r1, c1) == (r, c) and (r2, c2) == (nr, nc)) or \
                       ((r2, c2) == (r, c) and (r1, c1) == (nr, nc)):
                        bridge_key = (r1, c1, r2, c2)
                        current_bridge = bridges.get(bridge_key, 0)
                        
                        if current_bridge < 2:
                            # Check if not crossing
                            if current_bridge == 0 and self._check_bridge_crosses(bridge_key, bridges):
                                continue
                            
                            # Get neighbor remaining capacity
                            neighbor_target = None
                            for r_i, c_i, target_i in self.islands:
                                if (r_i, c_i) == (nr, nc):
                                    neighbor_target = target_i
                                    break
                            
                            if neighbor_target:
                                neighbor_current = self._get_bridge_count(bridges, nr, nc)
                                neighbor_remaining = neighbor_target - neighbor_current
                                capacity = min(2 - current_bridge, neighbor_remaining)
                                if capacity > 0:
                                    available.append((bridge_key, capacity, current_bridge))
                        break
            
            if not available:
                return None  # Impossible state
            
            # Calculate total available capacity
            total_capacity = sum(cap for _, cap, _ in available)
            
            if total_capacity < deficit:
                return None  # Impossible state
            
            # FORCED: Only one available bridge
            if len(available) == 1:
                bridge_key, capacity, current_bridge = available[0]
                needed = min(capacity, deficit)
                new_count = current_bridge + needed
                # Check for conflicts - must be consistent
                if bridge_key in forced:
                    if forced[bridge_key] < new_count:
                        forced[bridge_key] = new_count
                else:
                    forced[bridge_key] = new_count
            
            # FORCED: Must use all capacity
            elif total_capacity == deficit:
                for bridge_key, capacity, current_bridge in available:
                    new_count = current_bridge + capacity
                    # Check for conflicts - must be consistent
                    if bridge_key in forced:
                        # If already forced to a different value, take minimum to avoid over-assignment
                        if forced[bridge_key] != new_count:
                            # This indicates a conflict - one island says "must add X", another says "must add Y"
                            # We should not force if there's a conflict
                            pass
                        else:
                            forced[bridge_key] = new_count
                    else:
                        forced[bridge_key] = new_count
        
        return forced
    
    def _is_complete(self, bridges):
        """Check if solution is complete"""
        for r, c, target_value in self.islands:
            if self._get_bridge_count(bridges, r, c) != target_value:
                return False
        
        island_coords = [(r, c) for r, c, _ in self.islands]
        return is_connected(island_coords, bridges)
    
    def _get_most_constrained_bridge(self, bridges, remaining_bridges):
        """MRV: Get bridge involving island with fewest remaining options"""
        best_bridge = None
        min_options = float('inf')
        
        for bridge_key in remaining_bridges:
            r1, c1, r2, c2 = bridge_key
            
            # Count options for both islands
            for r, c in [(r1, c1), (r2, c2)]:
                target = None
                for r_i, c_i, target_i in self.islands:
                    if (r_i, c_i) == (r, c):
                        target = target_i
                        break
                
                if target:
                    current = self._get_bridge_count(bridges, r, c)
                    deficit = target - current
                    
                    if deficit > 0:
                        # Count available neighbors
                        available_count = 0
                        for nr, nc in self.grid.get_neighbors(r, c):
                            for (rb1, cb1, rb2, cb2) in self.possible_bridges:
                                if ((rb1, cb1) == (r, c) and (rb2, cb2) == (nr, nc)) or \
                                   ((rb2, cb2) == (r, c) and (rb1, cb1) == (nr, nc)):
                                    bkey = (rb1, cb1, rb2, cb2)
                                    if bridges.get(bkey, 0) < 2:
                                        if bridges.get(bkey, 0) == 0:
                                            if not self._check_bridge_crosses(bkey, bridges):
                                                available_count += 1
                                        else:
                                            available_count += 1
                                    break
                        
                        if available_count < min_options:
                            min_options = available_count
                            best_bridge = bridge_key
        
        return best_bridge if best_bridge else (remaining_bridges[0] if remaining_bridges else None)
    
    def _solve_recursive(self, bridges, assigned_bridges):
        """Recursive solving with MRV heuristic and constraint propagation"""
        self.iterations += 1
        
        if self.iterations > self.max_iterations:
            return None
        
        # Check for forced moves (constraint propagation)
        forced = self._detect_forced_moves(bridges)
        if forced is None:
            return None  # Impossible state
        
        if forced:
            # Apply forced moves
            new_bridges = bridges.copy()
            for bridge_key, count in forced.items():
                new_bridges[bridge_key] = count
                assigned_bridges.add(bridge_key)
            return self._solve_recursive(new_bridges, assigned_bridges)
        
        # Check if complete
        if self._is_complete(bridges):
            return bridges.copy()
        
        # Get remaining bridges to assign
        remaining = [b for b in self.possible_bridges if b not in assigned_bridges]
        if not remaining:
            return None
        
        # MRV: Choose most constrained bridge
        bridge_key = self._get_most_constrained_bridge(bridges, remaining)
        if bridge_key is None:
            return None
        
        # Try values in smart order (2, 1, 0)
        # Try higher values first if both islands need many bridges
        r1, c1, r2, c2 = bridge_key
        values = [2, 1, 0]
        
        for count in values:
            new_bridges = bridges.copy()
            new_assigned = assigned_bridges.copy()
            
            if count > 0:
                new_bridges[bridge_key] = count
                # Check crossing immediately
                if self._check_bridge_crosses(bridge_key, bridges):
                    continue
            
            new_assigned.add(bridge_key)
            
            if self._is_valid_partial(new_bridges):
                result = self._solve_recursive(new_bridges, new_assigned)
                if result is not None:
                    return result
        
        return None
    
    def solve(self, timeout=60.0, max_iterations=1000000):
        """
        Solve the puzzle with timeout and iteration limit
        Returns: (success, bridges, time_taken, iterations)
        """
        start_time = time.time()
        self.iterations = 0
        self.max_iterations = max_iterations
        self.start_time = start_time
        self.timeout = timeout
        
        result = self._solve_recursive({}, set())
        
        time_taken = time.time() - start_time
        
        if result is not None:
            # VERIFICATION: Double-check solution validity
            if not self._verify_solution(result):
                print("⚠️  WARNING: Constraint solver verification FAILED!")
                return False, {}, time_taken, self.iterations
            return True, result, time_taken, self.iterations
        
        return False, {}, time_taken, self.iterations
    
    def _verify_solution(self, bridges):
        """
        VERIFICATION: Check that solution is valid
        
        Returns: True if valid, False otherwise
        """
        # Check 1: All islands have correct degree
        for r, c, target_value in self.islands:
            bridge_count = self._get_bridge_count(bridges, r, c)
            if bridge_count != target_value:
                print(f"⚠️  Island at ({r},{c}) has {bridge_count} bridges, needs {target_value}")
                return False
        
        # Check 2: No bridges cross
        bridge_list = list(bridges.keys())
        for i in range(len(bridge_list)):
            for j in range(i + 1, len(bridge_list)):
                r1, c1, r2, c2 = bridge_list[i]
                r3, c3, r4, c4 = bridge_list[j]
                if self.grid.bridges_cross(r1, c1, r2, c2, r3, c3, r4, c4):
                    print(f"⚠️  Bridges ({r1},{c1})-({r2},{c2}) and ({r3},{c3})-({r4},{c4}) cross!")
                    return False
        
        # Check 3: All islands connected
        island_coords = [(r, c) for r, c, _ in self.islands]
        if not is_connected(island_coords, bridges):
            print("⚠️  Islands are not all connected")
            return False
        
        return True


def solve_with_constraint(input_file, output_file=None):
    """
    Solve puzzle using constraint-based backtracking solver
    Returns: (success, output_grid, time_taken, stats)
    """
    from grid_utils import read_input, write_output
    
    # Read input
    matrix = read_input(input_file)
    grid = Grid(matrix)
    
    # Solve
    solver = ConstraintSolver(grid)
    success, bridges, time_taken, iterations = solver.solve()
    
    if success:
        output_grid = grid.format_output(bridges)
        
        if output_file:
            write_output(output_file, output_grid)
        
        stats = {
            'time': time_taken,
            'iterations': iterations,
            'num_islands': len(grid.islands),
            'num_bridges': sum(bridges.values())
        }
        
        return True, output_grid, time_taken, stats
    
    return False, None, time_taken, {'iterations': iterations}
