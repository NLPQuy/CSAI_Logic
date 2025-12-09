"""
Main entry point for Hashiwokakero Solver
Runs all algorithms and compares performance
"""

import os
import sys
from constraint_solver import solve_with_constraint
from astar_solver import solve_with_astar
from other_solvers import solve_with_backtracking, solve_with_bruteforce
from grid_utils import read_input, Grid
import json


def print_grid(grid_data):
    """Print grid in readable format"""
    for row in grid_data:
        print('[' + ','.join([f'"{x}"' for x in row]) + ']')


def solve_puzzle(input_file, algorithm='all'):
    """
    Solve puzzle using specified algorithm
    algorithm: 'constraint', 'astar', 'backtracking', 'bruteforce', or 'all'
    """
    print(f"\n{'='*60}")
    print(f"Solving: {os.path.basename(input_file)}")
    print(f"{'='*60}")
    
    # Read and display input
    matrix = read_input(input_file)
    grid = Grid(matrix)
    
    print(f"\nGrid size: {grid.rows}x{grid.cols}")
    print(f"Number of islands: {len(grid.islands)}")
    print(f"\nInput grid:")
    for row in matrix:
        print(row)
    
    results = {}
    
    # Constraint Propagation
    if algorithm in ['constraint', 'all']:
        print(f"\n{'-'*60}")
        print("Algorithm: Constraint Propagation")
        print(f"{'-'*60}")
        try:
            output_file = input_file.replace('Inputs', 'Outputs').replace('.txt', '_constraint.txt')
            success, output_grid, time_taken, stats = solve_with_constraint(input_file, output_file)
            
            if success:
                print(f"Status: SOLVED")
                print(f"Time: {time_taken:.4f} seconds")
                print(f"Iterations: {stats['iterations']}")
                print(f"Bridges: {stats['num_bridges']}")
                print(f"\nSolution:")
                print_grid(output_grid)
                results['constraint'] = {'success': True, 'time': time_taken, 'stats': stats}
            else:
                print(f"Status: FAILED")
                print(f"Time: {time_taken:.4f} seconds")
                results['constraint'] = {'success': False, 'time': time_taken}
        except Exception as e:
            print(f"Error: {str(e)}")
            results['constraint'] = {'success': False, 'error': str(e)}
    
    # A*
    if algorithm in ['astar', 'all']:
        print(f"\n{'-'*60}")
        print("Algorithm: A* Search")
        print(f"{'-'*60}")
        try:
            output_file = input_file.replace('Inputs', 'Outputs').replace('.txt', '_astar.txt')
            success, output_grid, time_taken, stats = solve_with_astar(input_file, output_file)
            
            if success:
                print(f"Status: SOLVED")
                print(f"Time: {time_taken:.4f} seconds")
                print(f"Iterations: {stats['iterations']}")
                print(f"Bridges: {stats['num_bridges']}")
                print(f"\nSolution:")
                print_grid(output_grid)
                results['astar'] = {'success': True, 'time': time_taken, 'stats': stats}
            else:
                print(f"Status: FAILED")
                print(f"Time: {time_taken:.4f} seconds")
                results['astar'] = {'success': False, 'time': time_taken}
        except Exception as e:
            print(f"Error: {str(e)}")
            results['astar'] = {'success': False, 'error': str(e)}
    
    # Backtracking
    if algorithm in ['backtracking', 'all']:
        print(f"\n{'-'*60}")
        print("Algorithm: Backtracking")
        print(f"{'-'*60}")
        try:
            output_file = input_file.replace('Inputs', 'Outputs').replace('.txt', '_backtracking.txt')
            success, output_grid, time_taken, stats = solve_with_backtracking(input_file, output_file)
            
            if success:
                print(f"Status: SOLVED")
                print(f"Time: {time_taken:.4f} seconds")
                print(f"Iterations: {stats['iterations']}")
                print(f"Bridges: {stats['num_bridges']}")
                print(f"\nSolution:")
                print_grid(output_grid)
                results['backtracking'] = {'success': True, 'time': time_taken, 'stats': stats}
            else:
                print(f"Status: FAILED")
                print(f"Time: {time_taken:.4f} seconds")
                results['backtracking'] = {'success': False, 'time': time_taken}
        except Exception as e:
            print(f"Error: {str(e)}")
            results['backtracking'] = {'success': False, 'error': str(e)}
    
    # Brute Force (only for small grids)
    if algorithm in ['bruteforce', 'all']:
        if grid.rows <= 7 and grid.cols <= 7:  # Only small grids
            print(f"\n{'-'*60}")
            print("Algorithm: Brute Force")
            print(f"{'-'*60}")
            try:
                output_file = input_file.replace('Inputs', 'Outputs').replace('.txt', '_bruteforce.txt')
                success, output_grid, time_taken, stats = solve_with_bruteforce(input_file, output_file)
                
                if success:
                    print(f"Status: SOLVED")
                    print(f"Time: {time_taken:.4f} seconds")
                    print(f"Iterations: {stats['iterations']}")
                    print(f"Bridges: {stats['num_bridges']}")
                    print(f"\nSolution:")
                    print_grid(output_grid)
                    results['bruteforce'] = {'success': True, 'time': time_taken, 'stats': stats}
                else:
                    print(f"Status: FAILED")
                    print(f"Time: {time_taken:.4f} seconds")
                    results['bruteforce'] = {'success': False, 'time': time_taken}
            except Exception as e:
                print(f"Error: {str(e)}")
                results['bruteforce'] = {'success': False, 'error': str(e)}
        else:
            print(f"\n{'-'*60}")
            print("Algorithm: Brute Force - SKIPPED (grid too large)")
            print(f"{'-'*60}")
    
    # Summary
    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    for alg, result in results.items():
        if result['success']:
            print(f"{alg.upper():15} - Time: {result['time']:.4f}s - SUCCESS")
        else:
            print(f"{alg.upper():15} - FAILED")
    
    return results


def main():
    """Main function"""
    if len(sys.argv) > 1:
        # Solve specific file
        input_file = sys.argv[1]
        algorithm = sys.argv[2] if len(sys.argv) > 2 else 'all'
        
        if not os.path.exists(input_file):
            print(f"Error: File {input_file} not found")
            return
        
        solve_puzzle(input_file, algorithm)
    else:
        # Solve all input files
        inputs_dir = os.path.join(os.path.dirname(__file__), 'Inputs')
        
        if not os.path.exists(inputs_dir):
            print(f"Error: Inputs directory not found")
            return
        
        input_files = sorted([f for f in os.listdir(inputs_dir) if f.startswith('input-') and f.endswith('.txt')])
        
        if not input_files:
            print("No input files found")
            return
        
        print(f"Found {len(input_files)} input files")
        
        all_results = {}
        for input_file in input_files:
            file_path = os.path.join(inputs_dir, input_file)
            results = solve_puzzle(file_path, 'all')
            all_results[input_file] = results
        
        # Overall summary
        print(f"\n\n{'='*60}")
        print("OVERALL SUMMARY")
        print(f"{'='*60}")
        
        for filename, results in all_results.items():
            print(f"\n{filename}:")
            for alg, result in results.items():
                if result['success']:
                    print(f"  {alg:15} - {result['time']:.4f}s")
                else:
                    print(f"  {alg:15} - FAILED")


if __name__ == '__main__':
    main()
