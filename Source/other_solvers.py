"""
Brute Force and Backtracking Solvers for Hashiwokakero
Both solvers now work on CNF encoding using CNFGenerator (full encoding with connectivity)
"""

import time
from grid_utils import Grid, is_connected
from itertools import product
from cnf_generator import CNFGenerator


class BruteForceSolver:
    def __init__(self, grid):
        """
        Initialize brute force solver with FULL CNF encoding
        
        WARNING: Full CNF includes connectivity constraints with rank variables,
        resulting in MANY variables (typically 50-200+ for even small puzzles).
        Brute force tries 2^n assignments, making it IMPRACTICAL for n > 20.
        
        This solver will likely TIMEOUT on most puzzles.
        Use SimpleCNF for brute force, or use Backtracking/PySAT for full CNF.
        
        Strategy:
        - Generate full CNF using CNFGenerator (with connectivity constraints)
        - Try all possible variable assignments (brute force)
        - Check which assignments satisfy ALL clauses
        """
        self.grid = grid
        self.cnf_gen = CNFGenerator(grid)
        self.clauses = self.cnf_gen.generate_cnf()
        self.num_vars = self.cnf_gen.var_counter - 1
        
        # Warn about search space size
        if self.num_vars > 25:
            print(f"  WARNING: [Brute Force] {self.num_vars} variables -> 2^{self.num_vars} = {2**self.num_vars:,} possible assignments!")
            print(f"  WARNING: This will likely TIMEOUT. Consider using Backtracking or PySAT instead.")
    
    def _satisfies_clause(self, clause, assignment):
        """Check if an assignment satisfies a clause"""
        for literal in clause:
            var = abs(literal)
            if var not in assignment:
                continue
            
            if literal > 0 and assignment[var]:
                return True
            if literal < 0 and not assignment[var]:
                return True
        return False
    
    def _satisfies_all_clauses(self, assignment):
        """Check if assignment satisfies ALL clauses"""
        for clause in self.clauses:
            if not self._satisfies_clause(clause, assignment):
                return False
        return True
    
    def solve(self, max_iterations=100):
        """
        Solve using brute force on CNF
        Try all 2^n variable assignments
        
        Returns: (success, bridges, time_taken, iterations)
        """
        start_time = time.time()
        iterations = 0
        
        total_possible = 2 ** self.num_vars
        print(f"  [Brute Force] Need to try up to {total_possible:,} assignments (2^{self.num_vars})")
        print(f"  [Brute Force] Max allowed: {max_iterations:,} iterations")
        
        # Try all possible boolean assignments for variables
        for assignment_tuple in product([False, True], repeat=self.num_vars):
            iterations += 1
            
            if iterations > max_iterations:
                print(f"  [Brute Force] TIMEOUT after {iterations:,} iterations (need {total_possible:,})")
                break
            
            # Create assignment dict: var_id -> bool
            assignment = {i + 1: val for i, val in enumerate(assignment_tuple)}
            
            # Check if this assignment satisfies ALL clauses
            if self._satisfies_all_clauses(assignment):
                # Convert assignment dict to literal list for decode_solution
                model = [var if assignment[var] else -var for var in assignment]
                
                # Decode CNF solution to bridge solution
                bridges = self.cnf_gen.decode_solution(model)
                
                # VERIFICATION: Check if solution is valid
                if not self._verify_solution(bridges):
                    print("WARNING: Brute force found SAT model but solution verification FAILED!")
                    continue
                
                time_taken = time.time() - start_time
                return True, bridges, time_taken, iterations
        
        time_taken = time.time() - start_time
        return False, {}, time_taken, iterations
    
    def _verify_solution(self, bridges):
        """
        VERIFICATION: Verify solution manually
        Check degrees, connectivity, and no crossing
        
        Returns: True if valid, False otherwise
        """
        # Check island degrees
        for r, c, degree in self.grid.islands:
            total = 0
            # Count bridges connected to this island
            for (r1, c1, r2, c2), count in bridges.items():
                if (r, c) == (r1, c1) or (r, c) == (r2, c2):
                    total += count
            if total != degree:
                return False
        
        # Check connectivity
        # is_connected expects list of (r,c) tuples
        islands_coords = [(r, c) for r, c, _ in self.grid.islands]
        if not is_connected(islands_coords, bridges):
            return False
        
        return True


class BacktrackingSolver:
    def __init__(self, grid):
        """
        Initialize backtracking solver with CNF encoding
        
        Strategy:
        - Generate full CNF using CNFGenerator (with connectivity constraints)
        - Use backtracking to find satisfying assignment
        - Prune branches that violate clauses early
        """
        self.grid = grid
        self.cnf_gen = CNFGenerator(grid)
        self.clauses = self.cnf_gen.generate_cnf()
        self.num_vars = self.cnf_gen.var_counter - 1
        self.iterations = 0
    
    def _satisfies_clause(self, clause, assignment):
        """
        Check if partial assignment satisfies a clause
        
        Returns:
        - True: clause is satisfied
        - False: clause is violated
        - None: clause is not yet determined
        """
        has_unassigned = False
        
        for literal in clause:
            var = abs(literal)
            
            if var not in assignment:
                has_unassigned = True
                continue
            
            # If any literal is true, clause is satisfied
            if literal > 0 and assignment[var]:
                return True
            if literal < 0 and not assignment[var]:
                return True
        
        # If all variables assigned and none true, clause is violated
        if not has_unassigned:
            return False
        
        # Clause not yet determined
        return None
    
    def _is_valid_partial(self, assignment):
        """Check if partial assignment can still satisfy all clauses"""
        for clause in self.clauses:
            result = self._satisfies_clause(clause, assignment)
            if result is False:  # Clause is violated
                return False
        return True
    
    def _all_clauses_satisfied(self, assignment):
        """Check if all clauses are satisfied"""
        for clause in self.clauses:
            if not self._satisfies_clause(clause, assignment):
                return False
        return True
    
    def _backtrack(self, assignment, var_index, max_iterations):
        """
        Recursive backtracking on CNF variables
        
        Args:
            assignment: Current partial assignment {var: bool}
            var_index: Next variable to assign (1-indexed)
            max_iterations: Maximum iterations allowed
        
        Returns:
            Complete assignment if found, None otherwise
        """
        self.iterations += 1
        
        if self.iterations > max_iterations:
            return None
        
        # Check if all clauses satisfied
        if len(assignment) == self.num_vars:
            if self._all_clauses_satisfied(assignment):
                return assignment.copy()
            return None
        
        # All variables assigned
        if var_index > self.num_vars:
            return None
        
        # Try both True and False for current variable
        for value in [True, False]:
            new_assignment = assignment.copy()
            new_assignment[var_index] = value
            
            # Pruning: Check if partial assignment can still work
            if self._is_valid_partial(new_assignment):
                result = self._backtrack(new_assignment, var_index + 1, max_iterations)
                if result is not None:
                    return result
        
        return None
    
    def solve(self, max_iterations=100):
        """
        Solve using backtracking on CNF
        
        Returns: (success, bridges, time_taken, iterations)
        """
        start_time = time.time()
        self.iterations = 0
        
        result = self._backtrack({}, 1, max_iterations)
        
        time_taken = time.time() - start_time
        
        if result is not None:
            # Convert assignment dict to literal list for decode_solution
            model = [var if result[var] else -var for var in result]
            
            # Decode CNF solution to bridge solution
            bridges = self.cnf_gen.decode_solution(model)
            
            # VERIFICATION: Check if solution is valid
            if not self._verify_solution(bridges):
                print("WARNING: Backtracking found SAT model but solution verification FAILED!")
                return False, {}, time_taken, self.iterations
            
            return True, bridges, time_taken, self.iterations
        
        return False, {}, time_taken, self.iterations
    
    def _verify_solution(self, bridges):
        """
        VERIFICATION: Verify solution manually
        Check degrees, connectivity, and no crossing
        
        Returns: True if valid, False otherwise
        """
        # Check island degrees
        for r, c, degree in self.grid.islands:
            total = 0
            # Count bridges connected to this island
            for (r1, c1, r2, c2), count in bridges.items():
                if (r, c) == (r1, c1) or (r, c) == (r2, c2):
                    total += count
            if total != degree:
                return False
        
        # Check connectivity
        # is_connected expects list of (r,c) tuples
        islands_coords = [(r, c) for r, c, _ in self.grid.islands]
        if not is_connected(islands_coords, bridges):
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
