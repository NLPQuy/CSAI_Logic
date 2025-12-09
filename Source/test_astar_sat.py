from astar_solver import solve_with_astar

# Test on smaller input first
test_inputs = ['Inputs/input-01.txt']

for input_file in test_inputs:
    print(f"\n{'='*60}")
    print(f"Testing A* SAT Solver on {input_file}...")
    print('='*60)
    
    success, output, time_taken, stats = solve_with_astar(input_file)
    print(f'\nSuccess: {success}')
    print(f'Time: {time_taken:.4f}s')
    print(f'Stats: {stats}')
    
    if success:
        print("\nSolution:")
        print(output)
    
    if not success:
        break  # Stop if failed
