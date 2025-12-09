"""
Brute Force and Backtracking Solvers for Hashiwokakero
"""

import time
from grid_utils import Grid, is_connected
from itertools import product


class BruteForceSolver:
    def __init__(self, grid):
        """Initialize brute force solver"""
        self.grid = grid
        self.islands = [(r, c, v) for r, c, v in grid.islands]
        self.possible_bridges = self._get_possible_bridges()
    
    def _get_possible_bridges(self):
        """Get all possible bridges"""
        bridges = []
        for i, (r1, c1, _) in enumerate(self.islands):
            for j, (r2, c2, _) in enumerate(self.islands):
                if i < j and self.grid.can_connect(r1, c1, r2, c2):
                    bridges.append((r1, c1, r2, c2))
        return bridges
    
    def _is_valid_solution(self, bridge_config):
        """Check if a bridge configuration is valid"""
        bridges = {}
        for i, count in enumerate(bridge_config):
            if count > 0:
                bridges[self.possible_bridges[i]] = count
        
        # Check each island has correct number of bridges
        for r, c, target_value in self.islands:
            bridge_count = 0
            for (r1, c1, r2, c2), count in bridges.items():
                if (r1, c1) == (r, c) or (r2, c2) == (r, c):
                    bridge_count += count
            if bridge_count != target_value:
                return False
        
        # Check no bridges cross
        bridge_list = list(bridges.keys())
        for i in range(len(bridge_list)):
            for j in range(i + 1, len(bridge_list)):
                r1, c1, r2, c2 = bridge_list[i]
                r3, c3, r4, c4 = bridge_list[j]
                if self.grid.bridges_cross(r1, c1, r2, c2, r3, c3, r4, c4):
                    return False
        
        # Check all islands connected
        island_coords = [(r, c) for r, c, _ in self.islands]
        if not is_connected(island_coords, bridges):
            return False
        
        return True
    
    def solve(self, max_iterations=1000000):
        """
        Solve using brute force - try all combinations
        Returns: (success, bridges, time_taken, iterations)
        """
        start_time = time.time()
        
        # Each bridge can have 0, 1, or 2 bridges
        iterations = 0
        
        # Generate all possible combinations (this is exponential!)
        for config in product([0, 1, 2], repeat=len(self.possible_bridges)):
            iterations += 1
            
            if iterations > max_iterations:
                break
            
            if self._is_valid_solution(config):
                bridges = {}
                for i, count in enumerate(config):
                    if count > 0:
                        bridges[self.possible_bridges[i]] = count
                
                # VERIFICATION: Double-check solution
                if not self._verify_final_solution(bridges):
                    print("⚠️  WARNING: Brute force verification FAILED!")
                    continue
                
                time_taken = time.time() - start_time
                return True, bridges, time_taken, iterations
        
        time_taken = time.time() - start_time
        return False, {}, time_taken, iterations
    
    def _verify_final_solution(self, bridges):
        """
        VERIFICATION: Final check that solution is valid
        
        Returns: True if valid, False otherwise
        """
        # Check 1: All islands have correct degree
        for r, c, target_value in self.islands:
            bridge_count = 0
            for (r1, c1, r2, c2), count in bridges.items():
                if (r1, c1) == (r, c) or (r2, c2) == (r, c):
                    bridge_count += count
            if bridge_count != target_value:
                return False
        
        # Check 2: No bridges cross
        bridge_list = list(bridges.keys())
        for i in range(len(bridge_list)):
            for j in range(i + 1, len(bridge_list)):
                r1, c1, r2, c2 = bridge_list[i]
                r3, c3, r4, c4 = bridge_list[j]
                if self.grid.bridges_cross(r1, c1, r2, c2, r3, c3, r4, c4):
                    return False
        
        # Check 3: All islands connected
        island_coords = [(r, c) for r, c, _ in self.islands]
        if not is_connected(island_coords, bridges):
            return False
        
        return True


class BacktrackingSolver:
    def __init__(self, grid):
        """Initialize backtracking solver"""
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
                # Only add once (smaller island index first)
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
        """Check if island at (r,c) can still reach its target"""
        current = self._get_bridge_count(bridges, r, c)
        if current > target:
            return False
        
        # Count maximum possible additional bridges
        neighbors = self.grid.get_neighbors(r, c)
        max_additional = 0
        for nr, nc in neighbors:
            bridge_key = None
            for (r1, c1, r2, c2) in self.possible_bridges:
                if ((r1, c1) == (r, c) and (r2, c2) == (nr, nc)) or \
                   ((r2, c2) == (r, c) and (r1, c1) == (nr, nc)):
                    bridge_key = (r1, c1, r2, c2)
                    break
            
            if bridge_key:
                current_bridge = bridges.get(bridge_key, 0)
                max_additional += (2 - current_bridge)
        
        return current + max_additional >= target
    
    def _is_valid_partial(self, bridges):
        """Check if partial solution is valid"""
        # Check each island can still reach its target
        for r, c, target_value in self.islands:
            if not self._can_reach_target(bridges, r, c, target_value):
                return False
        
        # Check no bridges cross
        bridge_list = list(bridges.keys())
        for i in range(len(bridge_list)):
            for j in range(i + 1, len(bridge_list)):
                r1, c1, r2, c2 = bridge_list[i]
                r3, c3, r4, c4 = bridge_list[j]
                if bridges[bridge_list[i]] > 0 and bridges[bridge_list[j]] > 0:
                    if self.grid.bridges_cross(r1, c1, r2, c2, r3, c3, r4, c4):
                        return False
        
        return True
    
    def _is_complete(self, bridges):
        """Check if solution is complete and valid"""
        # All islands have correct count
        for r, c, target_value in self.islands:
            if self._get_bridge_count(bridges, r, c) != target_value:
                return False
        
        # All islands connected
        island_coords = [(r, c) for r, c, _ in self.islands]
        if not is_connected(island_coords, bridges):
            return False
        
        return True
    
    def _backtrack(self, bridges, index, max_iterations):
        """Recursive backtracking with better pruning"""
        self.iterations += 1
        
        if self.iterations > max_iterations:
            return None
        
        # Check if complete solution
        if self._is_complete(bridges):
            return bridges.copy()
        
        # If we've tried all bridges
        if index >= len(self.possible_bridges):
            return None
        
        # Try different counts for current bridge (0, 1, 2)
        bridge_key = self.possible_bridges[index]
        
        for count in [0, 1, 2]:
            new_bridges = bridges.copy()
            if count > 0:
                new_bridges[bridge_key] = count
            
            if self._is_valid_partial(new_bridges):
                result = self._backtrack(new_bridges, index + 1, max_iterations)
                if result is not None:
                    return result
        
        return None
    
    def solve(self, max_iterations=1000000):
        """
        Solve using backtracking
        Returns: (success, bridges, time_taken, iterations)
        """
        start_time = time.time()
        self.iterations = 0
        
        result = self._backtrack({}, 0, max_iterations)
        
        time_taken = time.time() - start_time
        
        if result is not None:
            # VERIFICATION: Double-check solution validity
            if not self._verify_final_solution(result):
                print("⚠️  WARNING: Backtracking solver verification FAILED!")
                return False, {}, time_taken, self.iterations
            return True, result, time_taken, self.iterations
        
        return False, {}, time_taken, self.iterations
    
    def _verify_final_solution(self, bridges):
        """
        VERIFICATION: Final check that solution is valid
        
        Returns: True if valid, False otherwise
        """
        # Check 1: All islands have correct degree
        for r, c, target_value in self.islands:
            bridge_count = self._get_bridge_count(bridges, r, c)
            if bridge_count != target_value:
                return False
        
        # Check 2: No bridges cross
        bridge_list = list(bridges.keys())
        for i in range(len(bridge_list)):
            for j in range(i + 1, len(bridge_list)):
                r1, c1, r2, c2 = bridge_list[i]
                r3, c3, r4, c4 = bridge_list[j]
                if self.grid.bridges_cross(r1, c1, r2, c2, r3, c3, r4, c4):
                    return False
        
        # Check 3: All islands connected
        island_coords = [(r, c) for r, c, _ in self.islands]
        if not is_connected(island_coords, bridges):
            return False
        
        return True


def solve_with_bruteforce(input_file, output_file=None):
    """Solve with brute force"""
    from grid_utils import read_input, write_output
    
    matrix = read_input(input_file)
    grid = Grid(matrix)
    
    solver = BruteForceSolver(grid)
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


def solve_with_backtracking(input_file, output_file=None):
    """Solve with backtracking"""
    from grid_utils import read_input, write_output
    
    matrix = read_input(input_file)
    grid = Grid(matrix)
    
    solver = BacktrackingSolver(grid)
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
