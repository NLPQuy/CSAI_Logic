"""
Web interface for Hashiwokakero Solver
Flask-based web application
"""

from flask import Flask, render_template, request, jsonify, send_file
import os
import json
import time
import tracemalloc
import io
import base64
import threading
import uuid
from grid_utils import read_input, write_output, Grid
from pysat_cnf_solver import solve_with_pysat_cnf
from astar_solver import solve_with_astar
from other_solvers import solve_with_backtracking, solve_with_bruteforce

app = Flask(__name__)

# Configure upload folder
UPLOAD_FOLDER = 'temp_uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Global state for cancellation
active_sessions = {}  # {session_id: {'stop': bool, 'thread': thread}}
sessions_lock = threading.Lock()


@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')


@app.route('/api/cancel', methods=['POST'])
def cancel_solve():
    """Cancel active solving session"""
    try:
        data = request.json
        session_id = data.get('session_id')
        
        with sessions_lock:
            if session_id in active_sessions:
                active_sessions[session_id]['stop'] = True
                return jsonify({'success': True, 'message': 'Cancellation requested'})
            else:
                return jsonify({'success': False, 'message': 'Session not found'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/get_encoding_steps/<algorithm>')
def get_encoding_steps(algorithm):
    """Get encoding steps for visualization"""
    steps = {
        'pysat_cnf': [
            {'step': 1, 'name': 'Bridge Validity', 'desc': 'var_2 → var_1 (if 2 bridges, must have ≥1)'},
            {'step': 2, 'name': 'Island Degrees', 'desc': 'Sum of bridges = island degree (with auxiliary vars)'},
            {'step': 3, 'name': 'Connectivity', 'desc': 'Spanning tree with rank ordering (prevents cycles)'},
            {'step': 4, 'name': 'No Crossing', 'desc': 'Horizontal and vertical bridges cannot cross'}
        ],
        'astar': [
            {'step': 1, 'name': 'Simplified CNF', 'desc': 'Bridge validity: var_2 → var_1'},
            {'step': 2, 'name': 'Island Degrees', 'desc': 'Direct encoding without helper variables'},
            {'step': 3, 'name': 'No Crossing', 'desc': 'Forbid crossing bridge pairs'},
            {'step': 4, 'name': 'A* Search', 'desc': 'Find SAT model + verify connectivity'}
        ],
        'backtracking': [
            {'step': 1, 'name': 'Full CNF Encoding', 'desc': 'Bridge validity: var_2 → var_1'},
            {'step': 2, 'name': 'Island Degrees', 'desc': 'Sum of bridges = island degree (with auxiliary vars)'},
            {'step': 3, 'name': 'Connectivity', 'desc': 'Spanning tree with rank ordering'},
            {'step': 4, 'name': 'No Crossing', 'desc': 'Horizontal and vertical bridges cannot cross'},
            {'step': 5, 'name': 'Backtracking Search', 'desc': 'DFS with early pruning on CNF clauses'}
        ],
        'bruteforce': [
            {'step': 1, 'name': 'Full CNF Encoding', 'desc': 'Bridge validity: var_2 → var_1'},
            {'step': 2, 'name': 'Island Degrees', 'desc': 'Sum of bridges = island degree (with auxiliary vars)'},
            {'step': 3, 'name': 'Connectivity', 'desc': 'Spanning tree with rank ordering'},
            {'step': 4, 'name': 'No Crossing', 'desc': 'Horizontal and vertical bridges cannot cross'},
            {'step': 5, 'name': 'Brute Force Search', 'desc': 'Try all 2^n boolean assignments'}
        ]
    }
    return jsonify(steps.get(algorithm, []))


@app.route('/api/solve', methods=['POST'])
def solve():
    """Solve puzzle endpoint with cancellation support"""
    session_id = None
    try:
        data = request.json
        grid_input = data.get('grid', '')
        algorithm = data.get('algorithm', 'pysat_cnf')
        session_id = data.get('session_id') or str(uuid.uuid4())
        
        # Register session
        with sessions_lock:
            # Cancel any existing sessions
            for sid in list(active_sessions.keys()):
                active_sessions[sid]['stop'] = True
            
            active_sessions[session_id] = {
                'stop': False,
                'thread': threading.current_thread()
            }
        
        # Parse grid input
        lines = grid_input.strip().split('\n')
        matrix = []
        for line in lines:
            if line.strip():
                row = [int(x.strip()) for x in line.split(',')]
                matrix.append(row)
        
        if not matrix:
            return jsonify({'error': 'Invalid grid input'}), 400
        
        # Create temporary input file
        temp_input = os.path.join(UPLOAD_FOLDER, 'temp_input.txt')
        with open(temp_input, 'w') as f:
            for row in matrix:
                f.write(','.join(map(str, row)) + '\n')
        
        # Solve based on algorithm
        result = {}
        
        if algorithm == 'pysat_cnf':
            success, output_grid, time_taken, stats = solve_with_pysat_cnf(temp_input)
        elif algorithm == 'astar':
            success, output_grid, time_taken, stats = solve_with_astar(temp_input)
        elif algorithm == 'backtracking':
            success, output_grid, time_taken, stats = solve_with_backtracking(temp_input)
        elif algorithm == 'bruteforce':
            grid = Grid(matrix)
            if grid.rows > 7 or grid.cols > 7:
                return jsonify({'error': 'Grid too large for brute force (max 7x7)'}), 400
            success, output_grid, time_taken, stats = solve_with_bruteforce(temp_input)
        else:
            return jsonify({'error': 'Invalid algorithm'}), 400
        
        # Check if cancelled
        with sessions_lock:
            if session_id in active_sessions and active_sessions[session_id]['stop']:
                if os.path.exists(temp_input):
                    os.remove(temp_input)
                if session_id in active_sessions:
                    del active_sessions[session_id]
                return jsonify({
                    'success': False,
                    'cancelled': True,
                    'message': 'Solving cancelled by user'
                })
        
        # Clean up temp file
        if os.path.exists(temp_input):
            os.remove(temp_input)
        
        # Clean up session
        with sessions_lock:
            if session_id in active_sessions:
                del active_sessions[session_id]
        
        if success:
            return jsonify({
                'success': True,
                'solution': output_grid,
                'time': round(time_taken, 4),
                'stats': stats,
                'session_id': session_id
            })
        else:
            return jsonify({
                'success': False,
                'message': 'No solution found',
                'time': round(time_taken, 4),
                'session_id': session_id
            })
    
    except Exception as e:
        with sessions_lock:
            if session_id and session_id in active_sessions:
                del active_sessions[session_id]
        return jsonify({'error': str(e)}), 500


@app.route('/api/list_examples')
def list_examples():
    """List all available example puzzles organized by size"""
    try:
        examples = {}
        input_dir = 'input'
        
        # Scan size folders (3x3, 5x5, 7x7, etc.)
        for folder_name in os.listdir(input_dir):
            folder_path = os.path.join(input_dir, folder_name)
            
            if os.path.isdir(folder_path) and 'x' in folder_name and folder_name != '__template':
                # Get all input files in this folder
                files = []
                for filename in sorted(os.listdir(folder_path)):
                    if filename.endswith('.txt'):
                        file_path = os.path.join(folder_path, filename)
                        try:
                            matrix = read_input(file_path)
                            grid = Grid(matrix)
                            files.append({
                                'name': filename,
                                'path': os.path.join(folder_name, filename),
                                'islands': len(grid.islands)
                            })
                        except:
                            pass
                
                if files:
                    examples[folder_name] = files
        
        # Also add root level input files
        root_files = []
        for filename in sorted(os.listdir(input_dir)):
            if filename.endswith('.txt') and filename.startswith('input-'):
                file_path = os.path.join(input_dir, filename)
                try:
                    matrix = read_input(file_path)
                    grid = Grid(matrix)
                    root_files.append({
                        'name': filename,
                        'path': filename,
                        'size': f"{grid.rows}x{grid.cols}",
                        'islands': len(grid.islands)
                    })
                except:
                    pass
        
        if root_files:
            examples['Mixed'] = root_files
        
        return jsonify(examples)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/load_file', methods=['POST'])
def load_file():
    """Load puzzle from specific file path"""
    try:
        data = request.json
        file_path = data.get('path', '')
        
        # Sanitize path to prevent directory traversal
        file_path = file_path.replace('..', '')
        full_path = os.path.join('input', file_path)
        
        if not os.path.exists(full_path):
            return jsonify({'error': 'File not found'}), 404
        
        matrix = read_input(full_path)
        grid_str = '\n'.join([','.join(map(str, row)) for row in matrix])
        grid = Grid(matrix)
        
        return jsonify({
            'grid': grid_str,
            'size': f"{grid.rows}x{grid.cols}",
            'islands': len(grid.islands),
            'filename': os.path.basename(file_path)
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/load_example/<int:example_id>')
def load_example(example_id):
    """Load example puzzle"""
    try:
        input_file = os.path.join('input', f'input-{example_id:02d}.txt')
        
        if not os.path.exists(input_file):
            return jsonify({'error': 'Example not found'}), 404
        
        matrix = read_input(input_file)
        
        # Convert to string format
        grid_str = '\n'.join([','.join(map(str, row)) for row in matrix])
        
        grid = Grid(matrix)
        
        return jsonify({
            'grid': grid_str,
            'size': f"{grid.rows}x{grid.cols}",
            'islands': len(grid.islands)
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/compare_all', methods=['POST'])
def compare_all():
    """Compare all algorithms on the same puzzle"""
    try:
        data = request.json
        grid_input = data.get('grid', '')
        
        # Parse grid
        lines = grid_input.strip().split('\n')
        matrix = []
        for line in lines:
            if line.strip():
                row = [int(x.strip()) for x in line.split(',')]
                matrix.append(row)
        
        if not matrix:
            return jsonify({'error': 'Invalid grid input'}), 400
        
        grid = Grid(matrix)
        
        # Create temp file
        temp_input = os.path.join(UPLOAD_FOLDER, 'temp_input.txt')
        with open(temp_input, 'w') as f:
            for row in matrix:
                f.write(','.join(map(str, row)) + '\n')
        
        results = {}
        
        # PySAT CNF (True SAT)
        try:
            success, output_grid, time_taken, stats = solve_with_pysat_cnf(temp_input)
            results['pysat_cnf'] = {
                'success': success,
                'time': round(time_taken, 4),
                'solution': output_grid if success else None,
                'stats': stats if success else {},
                'name': 'PySAT CNF (Manual)'
            }
        except Exception as e:
            results['pysat_cnf'] = {'success': False, 'error': str(e), 'name': 'PySAT CNF (Manual)'}
        
        # A*
        try:
            success, output_grid, time_taken, stats = solve_with_astar(temp_input)
            results['astar'] = {
                'success': success,
                'time': round(time_taken, 4),
                'solution': output_grid if success else None,
                'stats': stats if success else {}
            }
        except Exception as e:
            results['astar'] = {'success': False, 'error': str(e)}
        
        # Backtracking
        try:
            success, output_grid, time_taken, stats = solve_with_backtracking(temp_input)
            results['backtracking'] = {
                'success': success,
                'time': round(time_taken, 4),
                'solution': output_grid if success else None,
                'stats': stats if success else {}
            }
        except Exception as e:
            results['backtracking'] = {'success': False, 'error': str(e)}
        
        # Brute force (only for small grids)
        if grid.rows <= 7 and grid.cols <= 7:
            try:
                success, output_grid, time_taken, stats = solve_with_bruteforce(temp_input)
                results['bruteforce'] = {
                    'success': success,
                    'time': round(time_taken, 4),
                    'solution': output_grid if success else None,
                    'stats': stats if success else {}
                }
            except Exception as e:
                results['bruteforce'] = {'success': False, 'error': str(e)}
        else:
            results['bruteforce'] = {'success': False, 'error': 'Grid too large'}
        
        # Clean up
        if os.path.exists(temp_input):
            os.remove(temp_input)
        
        return jsonify(results)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/profile_solve', methods=['POST'])
def profile_solve():
    """Detailed profiling with memory tracking"""
    try:
        data = request.json
        grid_input = data.get('grid', '')
        algorithm = data.get('algorithm', 'pysat_cnf')
        
        # Parse grid
        lines = grid_input.strip().split('\n')
        matrix = []
        for line in lines:
            if line.strip():
                row = [int(x.strip()) for x in line.split(',')]
                matrix.append(row)
        
        if not matrix:
            return jsonify({'error': 'Invalid grid input'}), 400
        
        # Create temp file
        temp_input = os.path.join(UPLOAD_FOLDER, 'temp_input.txt')
        with open(temp_input, 'w') as f:
            for row in matrix:
                f.write(','.join(map(str, row)) + '\n')
        
        # Start memory tracking
        tracemalloc.start()
        start_time = time.perf_counter()
        
        # Solve
        if algorithm == 'pysat_cnf':
            success, output_grid, time_taken, stats = solve_with_pysat_cnf(temp_input)
        elif algorithm == 'astar':
            success, output_grid, time_taken, stats = solve_with_astar(temp_input)
        elif algorithm == 'backtracking':
            success, output_grid, time_taken, stats = solve_with_backtracking(temp_input)
        elif algorithm == 'bruteforce':
            success, output_grid, time_taken, stats = solve_with_bruteforce(temp_input)
        else:
            return jsonify({'error': 'Invalid algorithm'}), 400
        
        end_time = time.perf_counter()
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        
        # Clean up
        if os.path.exists(temp_input):
            os.remove(temp_input)
        
        return jsonify({
            'success': success,
            'time': round(time_taken, 4),
            'profiling': {
                'memory_current': round(current / 1024 / 1024, 2),  # MB
                'memory_peak': round(peak / 1024 / 1024, 2),  # MB
                'total_time': round(end_time - start_time, 4)
            },
            'stats': stats if success else {}
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/batch_test', methods=['POST'])
def batch_test():
    """Run batch tests on multiple input files"""
    try:
        data = request.json
        input_ids = data.get('input_ids', [])
        algorithm = data.get('algorithm', 'pysat_cnf')
        
        results = []
        
        for input_id in input_ids:
            input_file = os.path.join('input', f'input-{input_id:02d}.txt')
            
            if not os.path.exists(input_file):
                results.append({
                    'input_id': input_id,
                    'success': False,
                    'error': 'File not found'
                })
                continue
            
            try:
                # Solve
                if algorithm == 'pysat_cnf':
                    success, output_grid, time_taken, stats = solve_with_pysat_cnf(input_file)
                elif algorithm == 'astar':
                    success, output_grid, time_taken, stats = solve_with_astar(input_file)
                elif algorithm == 'backtracking':
                    success, output_grid, time_taken, stats = solve_with_backtracking(input_file)
                elif algorithm == 'bruteforce':
                    success, output_grid, time_taken, stats = solve_with_bruteforce(input_file)
                else:
                    continue
                
                results.append({
                    'input_id': input_id,
                    'success': success,
                    'time': round(time_taken, 4),
                    'stats': stats if success else {}
                })
            
            except Exception as e:
                results.append({
                    'input_id': input_id,
                    'success': False,
                    'error': str(e)
                })
        
        return jsonify({'results': results})
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/get_cnf_details', methods=['POST'])
def get_cnf_details():
    """Get CNF clauses details for visualization"""
    try:
        data = request.json
        grid_input = data.get('grid', '')
        
        # Parse grid
        lines = grid_input.strip().split('\n')
        matrix = []
        for line in lines:
            if line.strip():
                row = [int(x.strip()) for x in line.split(',')]
                matrix.append(row)
        
        if not matrix:
            return jsonify({'error': 'Invalid grid input'}), 400
        
        grid = Grid(matrix)
        
        # Import CNF generator
        from cnf_generator import CNFGenerator
        cnf_gen = CNFGenerator(grid)
        cnf = cnf_gen.generate_cnf()
        
        # Categorize clauses
        clause_types = {
            'bridge_validity': [],
            'island_degree': [],
            'connectivity': [],
            'no_crossing': []
        }
        
        # Get some sample clauses (first 10 of each type)
        all_clauses = cnf.clauses
        
        return jsonify({
            'total_clauses': len(all_clauses),
            'total_variables': cnf.nv,
            'sample_clauses': all_clauses[:20],  # First 20 clauses as samples
            'statistics': {
                'num_islands': len(grid.islands),
                'num_possible_bridges': len(cnf_gen.bridge_vars) if hasattr(cnf_gen, 'bridge_vars') else 0
            }
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
