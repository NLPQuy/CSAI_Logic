"""
Test and Compare CNF Encoding Methods
Compare CNFGenerator (full) vs SimpleCNFGenerator (simplified)
Test on all input files and export statistics to CSV
"""

import os
import csv
import time
from grid_utils import Grid, read_input
from cnf_generator import CNFGenerator
from simple_cnf_generator import SimpleCNFGenerator


def test_cnf_encoding(input_file, grid_size):
    """
    Test both CNF encodings on a single input file
    
    Returns:
        dict with encoding statistics
    """
    # Read input and create grid
    matrix = read_input(input_file)
    grid = Grid(matrix)
    
    result = {
        'grid_size': grid_size,
        'file': os.path.basename(input_file),
        'num_islands': len(grid.islands),
        'num_possible_bridges': len(grid.bridges)
    }
    
    # Test Full CNF Generator
    try:
        start_time = time.time()
        full_gen = CNFGenerator(grid)
        full_clauses = full_gen.generate_cnf()
        full_time = time.time() - start_time
        
        full_num_vars = full_gen.var_counter - 1
        full_num_clauses = len(full_clauses)
        full_avg_clause_len = sum(len(clause) for clause in full_clauses) / full_num_clauses if full_num_clauses > 0 else 0
        
        result['full_vars'] = full_num_vars
        result['full_clauses'] = full_num_clauses
        result['full_avg_clause_len'] = round(full_avg_clause_len, 2)
        result['full_encode_time'] = round(full_time, 4)
    except Exception as e:
        result['full_vars'] = 'ERROR'
        result['full_clauses'] = 'ERROR'
        result['full_avg_clause_len'] = 'ERROR'
        result['full_encode_time'] = 'ERROR'
        result['full_error'] = str(e)
    
    # Test Simple CNF Generator
    try:
        start_time = time.time()
        simple_gen = SimpleCNFGenerator(grid)
        simple_clauses = simple_gen.generate_cnf()
        simple_time = time.time() - start_time
        
        simple_num_vars = simple_gen.var_counter - 1
        simple_num_clauses = len(simple_clauses)
        simple_avg_clause_len = sum(len(clause) for clause in simple_clauses) / simple_num_clauses if simple_num_clauses > 0 else 0
        
        result['simple_vars'] = simple_num_vars
        result['simple_clauses'] = simple_num_clauses
        result['simple_avg_clause_len'] = round(simple_avg_clause_len, 2)
        result['simple_encode_time'] = round(simple_time, 4)
    except Exception as e:
        result['simple_vars'] = 'ERROR'
        result['simple_clauses'] = 'ERROR'
        result['simple_avg_clause_len'] = 'ERROR'
        result['simple_encode_time'] = 'ERROR'
        result['simple_error'] = str(e)
    
    # Calculate differences
    if result.get('full_vars') != 'ERROR' and result.get('simple_vars') != 'ERROR':
        result['var_reduction'] = result['full_vars'] - result['simple_vars']
        result['var_reduction_pct'] = round((result['var_reduction'] / result['full_vars']) * 100, 1) if result['full_vars'] > 0 else 0
        result['clause_reduction'] = result['full_clauses'] - result['simple_clauses']
        result['clause_reduction_pct'] = round((result['clause_reduction'] / result['full_clauses']) * 100, 1) if result['full_clauses'] > 0 else 0
    else:
        result['var_reduction'] = 'N/A'
        result['var_reduction_pct'] = 'N/A'
        result['clause_reduction'] = 'N/A'
        result['clause_reduction_pct'] = 'N/A'
    
    return result


def test_all_encodings():
    """Test both CNF encodings on all input files"""
    
    print("="*80)
    print("CNF ENCODING COMPARISON TEST")
    print("="*80)
    print()
    
    # Find all grid sizes
    input_base_dir = os.path.join(os.path.dirname(__file__), 'input')
    grid_sizes = []
    
    for item in os.listdir(input_base_dir):
        item_path = os.path.join(input_base_dir, item)
        if os.path.isdir(item_path) and item != '__template':
            grid_sizes.append(item)
    
    grid_sizes = sorted(grid_sizes, key=lambda x: int(x.split('x')[0]))
    
    print(f"Found grid sizes: {', '.join(grid_sizes)}")
    print()
    
    all_results = []
    
    # Test each grid size
    for grid_size in grid_sizes:
        print("="*80)
        print(f"Testing Grid Size: {grid_size}")
        print("="*80)
        
        grid_dir = os.path.join(input_base_dir, grid_size)
        input_files = sorted([f for f in os.listdir(grid_dir) if f.endswith('.txt')])
        
        print(f"Found {len(input_files)} test cases")
        print()
        
        grid_results = []
        
        for i, input_file in enumerate(input_files, 1):
            input_path = os.path.join(grid_dir, input_file)
            print(f"  [{i}/{len(input_files)}] {input_file}... ", end='', flush=True)
            
            result = test_cnf_encoding(input_path, grid_size)
            grid_results.append(result)
            all_results.append(result)
            
            # Print summary
            if result.get('full_vars') != 'ERROR' and result.get('simple_vars') != 'ERROR':
                print(f"✅ Full: {result['full_vars']} vars, {result['full_clauses']} clauses | " +
                      f"Simple: {result['simple_vars']} vars, {result['simple_clauses']} clauses | " +
                      f"Reduction: {result['var_reduction_pct']}% vars, {result['clause_reduction_pct']}% clauses")
            else:
                print("❌ ERROR")
        
        print()
        
        # Print grid size statistics
        valid_results = [r for r in grid_results if r.get('full_vars') != 'ERROR' and r.get('simple_vars') != 'ERROR']
        
        if valid_results:
            avg_full_vars = sum(r['full_vars'] for r in valid_results) / len(valid_results)
            avg_simple_vars = sum(r['simple_vars'] for r in valid_results) / len(valid_results)
            avg_full_clauses = sum(r['full_clauses'] for r in valid_results) / len(valid_results)
            avg_simple_clauses = sum(r['simple_clauses'] for r in valid_results) / len(valid_results)
            avg_full_clause_len = sum(r['full_avg_clause_len'] for r in valid_results) / len(valid_results)
            avg_simple_clause_len = sum(r['simple_avg_clause_len'] for r in valid_results) / len(valid_results)
            avg_var_reduction = sum(r['var_reduction_pct'] for r in valid_results) / len(valid_results)
            avg_clause_reduction = sum(r['clause_reduction_pct'] for r in valid_results) / len(valid_results)
            
            print(f"  {grid_size} Average Statistics:")
            print(f"    Full CNF      : {avg_full_vars:.1f} vars, {avg_full_clauses:.1f} clauses, {avg_full_clause_len:.2f} avg length")
            print(f"    Simple CNF    : {avg_simple_vars:.1f} vars, {avg_simple_clauses:.1f} clauses, {avg_simple_clause_len:.2f} avg length")
            print(f"    Reduction     : {avg_var_reduction:.1f}% vars, {avg_clause_reduction:.1f}% clauses")
            print()
    
    # Export to CSV
    csv_file = os.path.join(os.path.dirname(__file__), 'result_cnf_encoding.csv')
    
    with open(csv_file, 'w', newline='', encoding='utf-8') as f:
        fieldnames = [
            'grid_size', 'file', 'num_islands', 'num_possible_bridges',
            'full_vars', 'full_clauses', 'full_avg_clause_len', 'full_encode_time',
            'simple_vars', 'simple_clauses', 'simple_avg_clause_len', 'simple_encode_time',
            'var_reduction', 'var_reduction_pct', 'clause_reduction', 'clause_reduction_pct'
        ]
        
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        
        for result in all_results:
            # Filter out error fields for CSV
            row = {k: v for k, v in result.items() if k in fieldnames}
            writer.writerow(row)
    
    print("="*80)
    print("OVERALL SUMMARY")
    print("="*80)
    print()
    
    # Calculate overall statistics
    valid_all = [r for r in all_results if r.get('full_vars') != 'ERROR' and r.get('simple_vars') != 'ERROR']
    
    if valid_all:
        print(f"Total test cases: {len(all_results)}")
        print(f"Successful: {len(valid_all)}")
        print(f"Failed: {len(all_results) - len(valid_all)}")
        print()
        
        overall_avg_full_vars = sum(r['full_vars'] for r in valid_all) / len(valid_all)
        overall_avg_simple_vars = sum(r['simple_vars'] for r in valid_all) / len(valid_all)
        overall_avg_full_clauses = sum(r['full_clauses'] for r in valid_all) / len(valid_all)
        overall_avg_simple_clauses = sum(r['simple_clauses'] for r in valid_all) / len(valid_all)
        overall_avg_var_reduction = sum(r['var_reduction_pct'] for r in valid_all) / len(valid_all)
        overall_avg_clause_reduction = sum(r['clause_reduction_pct'] for r in valid_all) / len(valid_all)
        
        print("Overall Average Statistics:")
        print(f"  Full CNF      : {overall_avg_full_vars:.1f} vars, {overall_avg_full_clauses:.1f} clauses")
        print(f"  Simple CNF    : {overall_avg_simple_vars:.1f} vars, {overall_avg_simple_clauses:.1f} clauses")
        print(f"  Reduction     : {overall_avg_var_reduction:.1f}% vars, {overall_avg_clause_reduction:.1f}% clauses")
        print()
    
    print(f"Results exported to: {csv_file}")
    print()


if __name__ == '__main__':
    test_all_encodings()
