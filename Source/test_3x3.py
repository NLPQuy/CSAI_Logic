"""
Test script for 3x3 Hashiwokakero puzzles
Tests all solvers on 3x3 input files
"""

import os
import time
from grid_utils import Grid, read_input, write_output
from pysat_cnf_solver import solve_with_pysat_cnf
from astar_solver import solve_with_astar
from other_solvers import BruteForceSolver, BacktrackingSolver


def test_solver(solver_name, solver_func, input_file):
    """
    Test a solver on an input file
    
    Args:
        solver_name: Name of the solver
        solver_func: Solver function to call
        input_file: Path to input file
    
    Returns:
        dict with results
    """
    print(f"  Testing {solver_name}... ", end='', flush=True)
    
    try:
        start_time = time.time()
        
        if solver_name in ['A* SAT']:
            # These solvers use class-based interface
            matrix = read_input(input_file)
            grid = Grid(matrix)
            
            if solver_name == 'Brute Force':
                solver = BruteForceSolver(grid)
            else:
                solver = BacktrackingSolver(grid)
            
            success, bridges, solve_time, iterations = solver.solve(max_iterations=100000)
            
            result = {
                'success': success,
                'time': solve_time,
                'iterations': iterations,
                'bridges': bridges if success else None
            }
        else:
            # PySAT, Constraint, A*SAT use function-based interface
            success, output_grid, solve_time, stats = solver_func(input_file)
            
            result = {
                'success': success,
                'time': solve_time,
                'stats': stats,
                'output': output_grid if success else None
            }
        
        total_time = time.time() - start_time
        
        if result['success']:
            print(f"✅ SOLVED in {solve_time:.4f}s")
        else:
            print(f"❌ FAILED")
        
        return result
    
    except Exception as e:
        print(f"💥 ERROR: {str(e)}")
        return {
            'success': False,
            'error': str(e)
        }


def test_3x3_puzzles():
    """Test all solvers on 3x3 puzzles"""
    
    # Find all 3x3 input files
    input_dir = os.path.join(os.path.dirname(__file__), 'input', '3x3')
    input_files = sorted([f for f in os.listdir(input_dir) if f.endswith('.txt')])
    
    print("="*70)
    print("TESTING 3x3 HASHIWOKAKERO PUZZLES")
    print("="*70)
    
    # Solvers to test
    solvers = [
        ('PySAT CNF', solve_with_pysat_cnf),
        ('A* SAT', solve_with_astar),
        ('Brute Force', None),  # Special handling
        ('Backtracking', None),  # Special handling
    ]
    
    results = {}
    
    for input_file_name in input_files:
        input_path = os.path.join(input_dir, input_file_name)
        
        print(f"\n{'='*70}")
        print(f"Testing: {input_file_name}")
        print(f"{'='*70}")
        
        results[input_file_name] = {}
        
        for solver_name, solver_func in solvers:
            result = test_solver(solver_name, solver_func, input_path)
            results[input_file_name][solver_name] = result
    
    # Print summary
    print(f"\n{'='*70}")
    print("SUMMARY")
    print(f"{'='*70}")
    
    for input_file_name in input_files:
        print(f"\n{input_file_name}:")
        for solver_name in [s[0] for s in solvers]:
            result = results[input_file_name][solver_name]
            status = "✅ SOLVED" if result['success'] else "❌ FAILED"
            time_str = f"{result.get('time', 0):.4f}s" if result['success'] else "N/A"
            print(f"  {solver_name:25s}: {status:10s} ({time_str})")
    
    # Performance comparison
    print(f"\n{'='*70}")
    print("PERFORMANCE COMPARISON (Average solve time)")
    print(f"{'='*70}")
    
    avg_times = {}
    for solver_name in [s[0] for s in solvers]:
        times = [results[f][solver_name].get('time', 0) 
                 for f in input_files 
                 if results[f][solver_name]['success']]
        
        if times:
            avg_times[solver_name] = sum(times) / len(times)
            success_rate = len(times) / len(input_files) * 100
            print(f"{solver_name:25s}: {avg_times[solver_name]:.4f}s (Success: {success_rate:.0f}%)")
        else:
            print(f"{solver_name:25s}: N/A (No successful solves)")
    
    return results


if __name__ == '__main__':
    results = test_3x3_puzzles()
