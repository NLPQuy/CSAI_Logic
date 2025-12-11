"""
Main entry point for Hashiwokakero Solver
Runs all algorithms and compares performance
"""

import os
import sys
from pysat_cnf_solver import solve_with_pysat_cnf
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
    
    # Determine output directory based on input path structure
    # Extract grid size from path (e.g., input/3x3/input-01.txt -> Outputs/3x3/)
    # Normalize path to handle both forward and backward slashes
    normalized_path = input_file.replace('/', os.sep).replace('\\', os.sep)
    input_parts = normalized_path.split(os.sep)
    grid_size = None
    for i, part in enumerate(input_parts):
        if part == 'input' and i + 1 < len(input_parts):
            grid_size = input_parts[i + 1]
            break
    
    if grid_size and 'x' in grid_size:
        output_dir = os.path.join(os.path.dirname(__file__), 'Outputs', grid_size)
    else:
        output_dir = os.path.join(os.path.dirname(__file__), 'Outputs')
    
    os.makedirs(output_dir, exist_ok=True)
    base_filename = os.path.basename(input_file).replace('.txt', '')
    
    # PySAT CNF Solver
    if algorithm in ['pysat', 'all']:
        print(f"\n{'-'*60}")
        print("Algorithm: PySAT CNF Solver")
        print(f"{'-'*60}")
        try:
            output_file = os.path.join(output_dir, f'{base_filename}_pysat.txt')
            success, output_grid, time_taken, stats = solve_with_pysat_cnf(input_file, output_file)
            
            if success:
                print(f"Status: SOLVED")
                print(f"Time: {time_taken:.4f} seconds")
                print(f"Bridges: {stats.get('num_bridges', 'N/A')}")
                print(f"\nSolution:")
                print_grid(output_grid)
                results['pysat'] = {'success': True, 'time': time_taken, 'stats': stats}
            else:
                print(f"Status: FAILED")
                print(f"Time: {time_taken:.4f} seconds")
                results['pysat'] = {'success': False, 'time': time_taken}
        except Exception as e:
            print(f"Error: {str(e)}")
            results['pysat'] = {'success': False, 'error': str(e)}
    
    # A* SAT Solver
    if algorithm in ['astar', 'all']:
        print(f"\n{'-'*60}")
        print("Algorithm: A* SAT Solver")
        print(f"{'-'*60}")
        try:
            output_file = os.path.join(output_dir, f'{base_filename}_astar.txt')
            success, output_grid, time_taken, stats = solve_with_astar(input_file)
            
            if success:
                # Write output file
                from grid_utils import write_output
                write_output(output_file, output_grid)
                
                print(f"Status: SOLVED")
                print(f"Time: {time_taken:.4f} seconds")
                print(f"Nodes explored: {stats.get('nodes_explored', 'N/A')}")
                print(f"Bridges: {stats.get('num_bridges', 'N/A')}")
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
    
    # Backtracking Solver
    if algorithm in ['backtracking', 'all']:
        print(f"\n{'-'*60}")
        print("Algorithm: Backtracking")
        print(f"{'-'*60}")
        try:
            output_file = os.path.join(output_dir, f'{base_filename}_backtracking.txt')
            success, output_grid, time_taken, stats = solve_with_backtracking(input_file, output_file)
            
            if success:
                print(f"Status: SOLVED")
                print(f"Time: {time_taken:.4f} seconds")
                print(f"Iterations: {stats.get('iterations', 'N/A')}")
                print(f"Bridges: {stats.get('num_bridges', 'N/A')}")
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
    
    # Brute Force (only for very small grids - mostly for reference)
    if algorithm in ['bruteforce', 'all']:
        # Skip brute force for grids larger than 3x3 or more than 4 islands
        if grid.rows <= 3 and grid.cols <= 3 and len(grid.islands) <= 4:
            print(f"\n{'-'*60}")
            print("Algorithm: Brute Force")
            print(f"{'-'*60}")
            try:
                output_file = os.path.join(output_dir, f'{base_filename}_bruteforce.txt')
                success, output_grid, time_taken, stats = solve_with_bruteforce(input_file, output_file)
                
                if success:
                    print(f"Status: SOLVED")
                    print(f"Time: {time_taken:.4f} seconds")
                    print(f"Iterations: {stats.get('iterations', 'N/A')}")
                    print(f"Bridges: {stats.get('num_bridges', 'N/A')}")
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
            print("Algorithm: Brute Force - SKIPPED (grid too large, use PySAT or Backtracking)")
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
        # Solve all input files from all grid sizes
        base_input = os.path.join(os.path.dirname(__file__), 'input')
        
        if not os.path.exists(base_input):
            print(f"Error: Input directory not found at {base_input}")
            return
        
        # Find all grid size directories
        grid_sizes = []
        for item in os.listdir(base_input):
            item_path = os.path.join(base_input, item)
            if os.path.isdir(item_path) and item != '__template':
                grid_sizes.append(item)
        
        grid_sizes = sorted(grid_sizes, key=lambda x: int(x.split('x')[0]))
        
        if not grid_sizes:
            print("No grid size directories found")
            return
        
        print(f"Found grid sizes: {', '.join(grid_sizes)}")
        print("(To test specific file, run: python main.py input/<size>/input-01.txt)")
        print()
        
        all_results = {}
        total_files = 0
        
        for grid_size in grid_sizes:
            grid_dir = os.path.join(base_input, grid_size)
            input_files = sorted([f for f in os.listdir(grid_dir) if f.startswith('input-') and f.endswith('.txt')])
            
            if not input_files:
                continue
            
            print(f"\n{'='*60}")
            print(f"Testing {grid_size} - {len(input_files)} files")
            print(f"{'='*60}")
            
            for input_file in input_files:
                file_path = os.path.join(grid_dir, input_file)
                results = solve_puzzle(file_path, 'all')
                all_results[f"{grid_size}/{input_file}"] = results
                total_files += 1
        
        # Overall summary
        print(f"\n\n{'='*60}")
        print("OVERALL SUMMARY")
        print(f"{'='*60}")
        print(f"\nTotal files tested: {total_files}")
        
        # Calculate success rates per algorithm
        alg_stats = {}
        for filename, results in all_results.items():
            for alg, result in results.items():
                if alg not in alg_stats:
                    alg_stats[alg] = {'success': 0, 'total': 0, 'time': []}
                alg_stats[alg]['total'] += 1
                if result['success']:
                    alg_stats[alg]['success'] += 1
                    alg_stats[alg]['time'].append(result['time'])
        
        print("\nAlgorithm Performance:")
        for alg, stats in alg_stats.items():
            success_rate = (stats['success'] / stats['total']) * 100 if stats['total'] > 0 else 0
            avg_time = sum(stats['time']) / len(stats['time']) if stats['time'] else 0
            print(f"  {alg.upper():15} - Success: {stats['success']}/{stats['total']} ({success_rate:.1f}%) - Avg time: {avg_time:.4f}s")


if __name__ == '__main__':
    main()
