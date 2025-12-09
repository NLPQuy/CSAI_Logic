"""Debug constraint solver on input-04"""

from grid_utils import Grid, read_input, is_connected
from constraint_solver import ConstraintSolver

input_file = 'Inputs/input-04.txt'
matrix = read_input(input_file)
grid = Grid(matrix)

print(f"Grid: {grid.rows}x{grid.cols}")
print(f"Islands: {len(grid.islands)}")

solver = ConstraintSolver(grid)

# Simulate forced moves propagation
bridges = {}
iteration = 0
while True:
    iteration += 1
    forced = solver._detect_forced_moves(bridges)
    
    if forced is None:
        print(f"\nIteration {iteration}: Impossible state detected!")
        break
    
    if not forced:
        print(f"\nIteration {iteration}: No more forced moves")
        break
    
    print(f"\nIteration {iteration}: Applying {len(forced)} forced moves")
    for bridge_key, count in forced.items():
        bridges[bridge_key] = count
    
    # Check if complete
    all_satisfied = True
    for r, c, target in grid.islands:
        current = solver._get_bridge_count(bridges, r, c)
        if current != target:
            all_satisfied = False
            break
    
    if all_satisfied:
        print("\nAll islands satisfied!")
        island_coords = [(r, c) for r, c, _ in grid.islands]
        connected = is_connected(island_coords, bridges)
        print(f"Connected: {connected}")
        if connected:
            print("\n✓ SOLUTION FOUND via forced moves only!")
            print(f"Total bridges: {sum(bridges.values())}")
        break
    
    if iteration > 10:
        print("\nToo many iterations, stopping")
        break

print(f"\nFinal state:")
print(f"  Total bridges assigned: {len(bridges)}")
print(f"  Islands status:")
for r, c, target in grid.islands:
    current = solver._get_bridge_count(bridges, r, c)
    print(f"    ({r},{c}): {current}/{target}")
