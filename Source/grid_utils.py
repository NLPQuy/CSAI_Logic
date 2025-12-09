class Grid:
    def __init__(self, matrix):
        """
        Initialize grid from input matrix
        matrix: 2D list where 0 = empty, 1-8 = islands
        """
        self.matrix = matrix
        self.rows = len(matrix)
        self.cols = len(matrix[0]) if matrix else 0
        self.islands = []
        self.bridges = {}  # (r1,c1,r2,c2): count
        
        # Find all islands
        for r in range(self.rows):
            for c in range(self.cols):
                if matrix[r][c] > 0:
                    self.islands.append((r, c, matrix[r][c]))
    
    def get_island_value(self, r, c):
        """Get the number on an island"""
        return self.matrix[r][c]
    
    def can_connect(self, r1, c1, r2, c2):
        """Check if two islands can be connected by a bridge"""
        # Must be on same row or column
        if r1 != r2 and c1 != c2:
            return False
        
        # Must be different islands
        if r1 == r2 and c1 == c2:
            return False
        
        # Check path is clear (no islands in between)
        if r1 == r2:  # Horizontal
            start, end = min(c1, c2), max(c1, c2)
            for c in range(start + 1, end):
                if self.matrix[r1][c] > 0:
                    return False
        else:  # Vertical
            start, end = min(r1, r2), max(r1, r2)
            for r in range(start + 1, end):
                if self.matrix[r][c1] > 0:
                    return False
        
        return True
    
    def get_neighbors(self, r, c):
        """Get all islands that can be connected to island at (r,c)"""
        neighbors = []
        
        # Check right
        for c2 in range(c + 1, self.cols):
            if self.matrix[r][c2] > 0:
                if self.can_connect(r, c, r, c2):
                    neighbors.append((r, c2))
                break
        
        # Check left
        for c2 in range(c - 1, -1, -1):
            if self.matrix[r][c2] > 0:
                if self.can_connect(r, c, r, c2):
                    neighbors.append((r, c2))
                break
        
        # Check down
        for r2 in range(r + 1, self.rows):
            if self.matrix[r2][c] > 0:
                if self.can_connect(r, c, r2, c):
                    neighbors.append((r2, c))
                break
        
        # Check up
        for r2 in range(r - 1, -1, -1):
            if self.matrix[r2][c] > 0:
                if self.can_connect(r, c, r2, c):
                    neighbors.append((r2, c))
                break
        
        return neighbors
    
    def bridges_cross(self, r1, c1, r2, c2, r3, c3, r4, c4):
        """Check if two bridges cross each other"""
        # If they share an endpoint, they don't cross
        if (r1, c1) in [(r3, c3), (r4, c4)] or (r2, c2) in [(r3, c3), (r4, c4)]:
            return False
        
        # One is horizontal, one is vertical
        if r1 == r2 and c3 == c4:  # First is horizontal, second is vertical
            h_row = r1
            h_col_min, h_col_max = min(c1, c2), max(c1, c2)
            v_col = c3
            v_row_min, v_row_max = min(r3, r4), max(r3, r4)
            
            if h_col_min < v_col < h_col_max and v_row_min < h_row < v_row_max:
                return True
        
        elif c1 == c2 and r3 == r4:  # First is vertical, second is horizontal
            v_col = c1
            v_row_min, v_row_max = min(r1, r2), max(r1, r2)
            h_row = r3
            h_col_min, h_col_max = min(c3, c4), max(c3, c4)
            
            if h_col_min < v_col < h_col_max and v_row_min < h_row < v_row_max:
                return True
        
        return False
    
    def format_output(self, bridges):
        """
        Format solution as output grid
        bridges: dict mapping (r1,c1,r2,c2) to count (1 or 2)
        """
        output = []
        for r in range(self.rows):
            row = []
            for c in range(self.cols):
                if self.matrix[r][c] > 0:
                    row.append(str(self.matrix[r][c]))
                else:
                    # Check if this cell has a bridge
                    cell_val = "0"
                    
                    # Check horizontal bridges
                    for (r1, c1, r2, c2), count in bridges.items():
                        if r1 == r2 == r:  # Horizontal bridge
                            if min(c1, c2) < c < max(c1, c2):
                                cell_val = "=" if count == 2 else "-"
                                break
                    
                    # Check vertical bridges
                    if cell_val == "0":
                        for (r1, c1, r2, c2), count in bridges.items():
                            if c1 == c2 == c:  # Vertical bridge
                                if min(r1, r2) < r < max(r1, r2):
                                    cell_val = "$" if count == 2 else "|"
                                    break
                    
                    row.append(cell_val)
            output.append(row)
        
        return output


def read_input(filename):
    """Read input file and return grid matrix"""
    matrix = []
    with open(filename, 'r') as f:
        for line in f:
            line = line.strip()
            if line:
                row = [int(x) for x in line.split(',')]
                matrix.append(row)
    return matrix


def write_output(filename, output_grid):
    """Write solution to output file"""
    with open(filename, 'w') as f:
        for row in output_grid:
            f.write('[' + ','.join([f'"{x}"' for x in row]) + ']\n')


def is_connected(islands, bridges):
    """Check if all islands are connected through bridges (DFS)"""
    if not islands:
        return True
    
    # Build adjacency list
    adj = {island: [] for island in islands}
    for (r1, c1, r2, c2), count in bridges.items():
        if count > 0:
            adj[(r1, c1)].append((r2, c2))
            adj[(r2, c2)].append((r1, c1))
    
    # DFS from first island
    visited = set()
    stack = [islands[0]]
    
    while stack:
        current = stack.pop()
        if current in visited:
            continue
        visited.add(current)
        for neighbor in adj.get(current, []):
            if neighbor not in visited:
                stack.append(neighbor)
    
    return len(visited) == len(islands)
