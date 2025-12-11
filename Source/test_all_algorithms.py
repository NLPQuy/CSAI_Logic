"""
Comprehensive Testing Script for All Hashiwokakero Solvers
Tests all 4 algorithms on all grid sizes and generates detailed comparison report
"""

import os
import time
import csv
import tracemalloc
import threading
from pathlib import Path
from grid_utils import Grid, read_input
from pysat_cnf_solver import solve_with_pysat_cnf
from astar_solver import solve_with_astar
from other_solvers import solve_with_backtracking, solve_with_bruteforce


class AlgorithmTester:
    def __init__(self):
        self.results = []
        self.algorithms = {
            'PySAT CNF': solve_with_pysat_cnf,
            'A* SAT': solve_with_astar,
            'Backtracking': solve_with_backtracking,
            'Brute Force': solve_with_bruteforce
        }
        
        # Time complexity estimates
        self.complexity = {
            'PySAT CNF': 'O(2^n) with optimizations',
            'A* SAT': 'O(b^d) where b=branching, d=depth',
            'Backtracking': 'O(2^n) with pruning',
            'Brute Force': 'O(2^n) no pruning'
        }
    
    def test_single_file(self, input_file, algorithm_name, timeout=60):
        """
        Test a single algorithm on a single input file with timeout support
        
        Returns:
            dict with results: success, time, memory, error_msg
        """
        algorithm = self.algorithms[algorithm_name]
        
        # Start memory tracking
        tracemalloc.start()
        start_mem = tracemalloc.get_traced_memory()[0]
        
        # Result container
        result_container = {'result': None, 'error': None}
        
        def run_algorithm():
            try:
                result_container['result'] = algorithm(input_file)
            except Exception as e:
                result_container['error'] = e
        
        # Run in thread with timeout
        start_time = time.time()
        thread = threading.Thread(target=run_algorithm, daemon=True)
        thread.start()
        thread.join(timeout=timeout)
        elapsed = time.time() - start_time
        
        success = False
        error_msg = None
        
        # Check if thread is still alive (timeout)
        if thread.is_alive():
            error_msg = f"TIMEOUT (>{timeout}s)"
            success = False
        elif result_container['error']:
            error_msg = str(type(result_container['error']).__name__)
            success = False
        elif result_container['result']:
            result = result_container['result']
            success = result[0] if isinstance(result, tuple) else result
            if not success:
                error_msg = "NO_SOLUTION"
        else:
            error_msg = "UNKNOWN_ERROR"
            success = False
        
        # Get memory usage
        current_mem, peak_mem = tracemalloc.get_traced_memory()
        memory_mb = (peak_mem - start_mem) / 1024 / 1024
        tracemalloc.stop()
        
        return {
            'success': success,
            'time': elapsed,
            'memory_mb': memory_mb,
            'error': error_msg
        }
    
    def test_grid_size(self, grid_size):
        """Test all algorithms on all files in a grid size folder"""
        input_dir = f'input/{grid_size}'
        
        if not os.path.exists(input_dir):
            print(f"⚠️  Skipping {grid_size} - directory not found")
            return
        
        # Get all input files
        input_files = sorted([
            os.path.join(input_dir, f) 
            for f in os.listdir(input_dir) 
            if f.endswith('.txt')
        ])
        
        if not input_files:
            print(f"⚠️  No input files in {grid_size}")
            return
        
        print(f"\n{'='*70}")
        print(f"Testing Grid Size: {grid_size}")
        print(f"{'='*70}")
        print(f"Found {len(input_files)} test cases")
        
        # Test each algorithm
        for algo_name in self.algorithms.keys():
            print(f"\n  Testing {algo_name}...")
            
            times = []
            memories = []
            failures = []
            errors = {}
            
            for i, input_file in enumerate(input_files, 1):
                filename = os.path.basename(input_file)
                print(f"    [{i}/{len(input_files)}] {filename}...", end=' ', flush=True)
                
                result = self.test_single_file(input_file, algo_name)
                
                if result['success']:
                    print(f"✅ {result['time']:.4f}s")
                    times.append(result['time'])
                    memories.append(result['memory_mb'])
                else:
                    print(f"❌ {result['error']}")
                    failures.append(filename)
                    error_type = result['error'] or 'UNKNOWN'
                    errors[error_type] = errors.get(error_type, 0) + 1
            
            # Calculate statistics
            success_rate = (len(times) / len(input_files)) * 100 if input_files else 0
            avg_time = sum(times) / len(times) if times else None
            avg_memory = sum(memories) / len(memories) if memories else None
            
            # Store result
            self.results.append({
                'algorithm': algo_name,
                'grid_size': grid_size,
                'total_tests': len(input_files),
                'successful': len(times),
                'failed': len(failures),
                'success_rate': success_rate,
                'avg_time': avg_time,
                'min_time': min(times) if times else None,
                'max_time': max(times) if times else None,
                'avg_memory_mb': avg_memory,
                'failed_cases': ', '.join(failures) if failures else 'None',
                'error_summary': ', '.join([f"{k}({v})" for k, v in errors.items()]) if errors else 'None',
                'time_complexity': self.complexity[algo_name]
            })
            
            # Print summary
            print(f"    Summary: {len(times)}/{len(input_files)} solved ({success_rate:.1f}%)")
            if times:
                print(f"    Average time: {avg_time:.4f}s (min: {min(times):.4f}s, max: {max(times):.4f}s)")
                print(f"    Average memory: {avg_memory:.2f} MB")
    
    def run_all_tests(self):
        """Run tests on all grid sizes"""
        print("="*70)
        print("COMPREHENSIVE HASHIWOKAKERO SOLVER COMPARISON")
        print("="*70)
        
        # Find all grid sizes
        input_base = 'input'
        grid_sizes = []
        
        if os.path.exists(input_base):
            for folder in sorted(os.listdir(input_base)):
                if os.path.isdir(os.path.join(input_base, folder)) and 'x' in folder and folder != '__template':
                    grid_sizes.append(folder)
        
        print(f"\nFound grid sizes: {', '.join(grid_sizes)}")
        
        # Test each grid size
        for grid_size in grid_sizes:
            self.test_grid_size(grid_size)
        
        # Generate reports
        self.print_summary_table()
        self.export_to_csv()
    
    def print_summary_table(self):
        """Print summary table to console"""
        print(f"\n\n{'='*70}")
        print("SUMMARY TABLE")
        print(f"{'='*70}\n")
        
        # Group by grid size
        grid_sizes = sorted(set(r['grid_size'] for r in self.results))
        
        for grid_size in grid_sizes:
            print(f"\n{grid_size}:")
            print(f"{'-'*70}")
            
            size_results = [r for r in self.results if r['grid_size'] == grid_size]
            
            # Print header
            print(f"{'Algorithm':<20} {'Success':<12} {'Avg Time':<12} {'Memory':<12} {'Notes'}")
            print(f"{'-'*70}")
            
            for r in size_results:
                success_str = f"{r['successful']}/{r['total_tests']} ({r['success_rate']:.0f}%)"
                time_str = f"{r['avg_time']:.4f}s" if r['avg_time'] else "N/A"
                mem_str = f"{r['avg_memory_mb']:.2f} MB" if r['avg_memory_mb'] else "N/A"
                
                notes = []
                if r['failed'] > 0:
                    notes.append(f"Failed: {r['error_summary']}")
                
                notes_str = '; '.join(notes) if notes else "OK"
                
                print(f"{r['algorithm']:<20} {success_str:<12} {time_str:<12} {mem_str:<12} {notes_str}")
        
        # Overall comparison
        print(f"\n\n{'='*70}")
        print("OVERALL PERFORMANCE RANKING")
        print(f"{'='*70}\n")
        
        # Calculate overall metrics
        algo_stats = {}
        for algo_name in self.algorithms.keys():
            algo_results = [r for r in self.results if r['algorithm'] == algo_name]
            
            total_success = sum(r['successful'] for r in algo_results)
            total_tests = sum(r['total_tests'] for r in algo_results)
            
            times = [r['avg_time'] for r in algo_results if r['avg_time'] is not None]
            avg_time = sum(times) / len(times) if times else float('inf')
            
            success_rate = (total_success / total_tests * 100) if total_tests > 0 else 0
            
            algo_stats[algo_name] = {
                'success_rate': success_rate,
                'avg_time': avg_time,
                'total_success': total_success,
                'total_tests': total_tests
            }
        
        # Sort by success rate, then by time
        ranked = sorted(algo_stats.items(), 
                       key=lambda x: (-x[1]['success_rate'], x[1]['avg_time']))
        
        print(f"{'Rank':<6} {'Algorithm':<20} {'Success Rate':<15} {'Avg Time':<12} {'Complexity'}")
        print(f"{'-'*70}")
        
        for rank, (algo_name, stats) in enumerate(ranked, 1):
            success_str = f"{stats['success_rate']:.1f}%"
            time_str = f"{stats['avg_time']:.4f}s" if stats['avg_time'] != float('inf') else "N/A"
            
            print(f"{rank:<6} {algo_name:<20} {success_str:<15} {time_str:<12} {self.complexity[algo_name]}")
    
    def export_to_csv(self, filename='test_results_2.csv'):
        """Export results to CSV file"""
        if not self.results:
            print("\n⚠️  No results to export")
            return
        
        csv_path = filename
        
        with open(csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'algorithm', 'grid_size', 'total_tests', 'successful', 'failed',
                'success_rate', 'avg_time', 'min_time', 'max_time',
                'avg_memory_mb', 'time_complexity', 'failed_cases', 'error_summary'
            ])
            
            writer.writeheader()
            writer.writerows(self.results)
        
        print(f"\n✅ Results exported to: {csv_path}")


def main():
    tester = AlgorithmTester()
    tester.run_all_tests()
    
    print("\n" + "="*70)
    print("Testing Complete!")
    print("="*70)


if __name__ == '__main__':
    main()
