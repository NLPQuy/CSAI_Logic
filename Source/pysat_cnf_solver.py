"""
True PySAT CNF Solver for Hashiwokakero
Uses proper CNF encoding and SAT solver
"""

from pysat.solvers import Glucose3
from grid_utils import Grid, is_connected, read_input, write_output
from cnf_generator import CNFGenerator
import time


class PySATCNFSolver:
    def __init__(self, grid):
        """Initialize CNF-based solver with grid"""
        self.grid = grid
        self.cnf_gen = CNFGenerator(grid, verbose=False)
    
    def solve(self, verbose: bool = False):
        """
        Solve the puzzle using PySAT with complete CNF encoding
        
        Args:
            verbose: Print encoding details
            
        Returns: (success, bridges, time_taken, stats)
        """
        start_time = time.time()
        
        # Generate CNF with complete encoding
        self.cnf_gen.verbose = verbose
        clauses = self.cnf_gen.generate_cnf()
        num_vars = self.cnf_gen.get_num_variables()
        
        if not clauses:
            return False, {}, 0, {'num_clauses': 0, 'num_vars': 0}
        
        if verbose:
            print(f"\nSolving with Glucose3 SAT solver...")
        
        # Try to solve with SAT, iterate until connected solution found
        solver = Glucose3()
        
        for clause in clauses:
            solver.add_clause(clause)
        
        # Try multiple solutions until we find a connected one
        max_attempts = 100
        attempt = 0
        
        while attempt < max_attempts and solver.solve():
            attempt += 1
            model = solver.get_model()
            bridges = self.cnf_gen.decode_solution(model)
            
            # Verify solution (checks connectivity)
            if self.cnf_gen.verify_solution(bridges):
                time_taken = time.time() - start_time
                solver.delete()
                
                stats = {
                    'num_clauses': len(clauses),
                    'num_vars': num_vars,
                    'num_bridges': sum(bridges.values()),
                    'attempts': attempt
                }
                
                if verbose:
                    print(f"SUCCESS! Found solution with {stats['num_bridges']} bridges")
                    print(f"Time: {time_taken:.4f}s (after {attempt} attempts)")
                
                return True, bridges, time_taken, stats
            
            # Solution not connected, add blocking clause to prevent this solution
            # Block by forbidding this exact assignment of bridge variables
            blocking_clause = []
            for bridge_key, (var_1, var_2) in self.cnf_gen.bridge_vars.items():
                (r1, c1), (r2, c2) = bridge_key
                count = bridges.get((r1, c1, r2, c2), 0)
                
                if count == 0:
                    # Was 0, require different (at least 1)
                    blocking_clause.append(var_1)
                elif count == 1:
                    # Was 1, require different (0 or 2)
                    blocking_clause.append(-var_1)
                    blocking_clause.append(var_2)
                elif count == 2:
                    # Was 2, require different (0 or 1)
                    blocking_clause.append(-var_2)
            
            if blocking_clause:
                solver.add_clause(blocking_clause)
            else:
                # No blocking clause possible, break
                break
            
            if verbose and attempt % 10 == 0:
                print(f"  Attempt {attempt}: Found solution but not connected, trying again...")
        
        solver.delete()
        time_taken = time.time() - start_time
        
        if verbose:
            print(f"FAILED - No connected solution found after {attempt} attempts")
            print(f"FAILED - No solution found")
            print(f"Time: {time_taken:.4f}s")
        
        return False, {}, time_taken, {'num_clauses': len(clauses), 'num_vars': num_vars}


def solve_with_pysat_cnf(input_file, output_file=None):
    """
    Solve puzzle using PySAT CNF solver
    Returns: (success, output_grid, time_taken, stats)
    """
    # Read input
    matrix = read_input(input_file)
    grid = Grid(matrix)
    
    # Solve
    solver = PySATCNFSolver(grid)
    success, bridges, time_taken, stats = solver.solve()
    
    if success:
        output_grid = grid.format_output(bridges)
        
        if output_file:
            write_output(output_file, output_grid)
        
        stats['time'] = time_taken
        stats['num_islands'] = len(grid.islands)
        
        return True, output_grid, time_taken, stats
    
    return False, None, time_taken, stats
