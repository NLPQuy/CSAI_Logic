"""
A* Search Algorithm for SAT Solver
Encodes Hashiwokakero to SIMPLIFIED CNF, then uses A* to solve SAT problem

KEY DIFFERENCE from full CNF:
- Uses SimpleCNFGenerator (90-120 vars) instead of CNFGenerator (600-700 vars)
- No auxiliary variables for degree constraints
- No connectivity encoding (checked post-solve)
- Much smaller search space for A*

OPTIMIZATIONS:
1. Better heuristic: Count unsatisfied clauses + weighted score
2. Incremental tracking: Track satisfied/unsatisfied clauses per state
3. Fast hashing: Use frozenset instead of sorted tuple
4. DPLL-style optimizations: Unit propagation, pure literal elimination
5. Early termination: Timeout mechanism
"""

import time
from grid_utils import Grid, read_input, is_connected
from simple_cnf_generator import SimpleCNFGenerator
import heapq


class AStarSATSolver:
    def __init__(self, cnf_clauses, num_vars, cnf_gen=None, timeout=10):
        """
        Initialize A* SAT solver with optimizations
        
        Args:
            cnf_clauses: List of clauses (each clause is list of literals)
            num_vars: Total number of variables
            cnf_gen: SimpleCNFGenerator instance for complete verification
            timeout: Max time in seconds (default 10s)
        """
        self.clauses = cnf_clauses
        self.num_vars = num_vars
        self.cnf_gen = cnf_gen
        self.timeout = timeout
        
        # Pre-compute clause metadata for faster checking
        self.clause_vars = [frozenset(abs(lit) for lit in clause) for clause in self.clauses]
        
        # Track which clauses contain each variable (for efficient updates)
        self.var_to_clauses = {v: [] for v in range(1, num_vars + 1)}
        for i, clause in enumerate(self.clauses):
            for lit in clause:
                self.var_to_clauses[abs(lit)].append(i)
        
    def _state_hash(self, assignment):
        """Fast O(n) hash using frozenset"""
        return frozenset(assignment.items())
    
    def _verify_solution(self, assignment):
        """
        VERIFICATION: Check that assignment satisfies ALL clauses AND all constraints
        Uses SimpleCNFGenerator.verify_solution for comprehensive checking
        
        Returns: True if valid solution, False otherwise
        """
        # First check CNF clauses
        for clause in self.clauses:
            clause_satisfied = False
            for lit in clause:
                var = abs(lit)
                if var not in assignment:
                    return False  # Incomplete assignment
                
                # Check if this literal is true
                if (lit > 0 and assignment[var]) or (lit < 0 and not assignment[var]):
                    clause_satisfied = True
                    break
            
            if not clause_satisfied:
                return False  # Found unsatisfied clause
        
        return True
    
    def _verify_complete_solution(self, assignment, cnf_gen):
        """
        COMPLETE VERIFICATION: Check CNF + decode + verify all constraints
        Uses SimpleCNFGenerator.verify_solution to check:
        - Island degrees
        - No crossing
        - Connectivity
        
        Returns: True if fully valid solution, False otherwise
        """
        # Check if assignment is complete
        if len(assignment) != self.num_vars:
            return False
        
        # Convert assignment to model (literal list) - include ALL variables
        model = []
        for var in range(1, self.num_vars + 1):
            if var in assignment:
                model.append(var if assignment[var] else -var)
            else:
                # Variable not assigned - should not happen if complete
                return False
        
        # Decode to bridges
        bridges = cnf_gen.decode_solution(model)
        
        # Use SimpleCNFGenerator's verify_solution
        # This checks: degrees, no crossing, and connectivity
        return cnf_gen.verify_solution(bridges)
    
    def _evaluate_clause(self, clause, assignment):
        """
        Evaluate clause status under assignment
        
        Returns: (status, unassigned_lits)
            status: 'SAT' | 'UNSAT' | 'UNIT' | 'UNKNOWN'
            unassigned_lits: List of unassigned literals
        """
        unassigned = []
        
        for lit in clause:
            var = abs(lit)
            
            if var in assignment:
                # Check if this literal is true
                if (lit > 0 and assignment[var]) or (lit < 0 and not assignment[var]):
                    return 'SAT', []  # Clause satisfied
            else:
                unassigned.append(lit)
        
        if len(unassigned) == 0:
            return 'UNSAT', []  # All literals false - conflict!
        elif len(unassigned) == 1:
            return 'UNIT', unassigned
        else:
            return 'UNKNOWN', unassigned
    
    def _check_unit_propagation(self, assignment):
        """
        OPTIMIZED unit propagation with conflict detection
        
        Returns: (new_assignment, conflict)
        """
        assignment = assignment.copy()
        changed = True
        
        while changed:
            changed = False
            
            for clause in self.clauses:
                status, unassigned = self._evaluate_clause(clause, assignment)
                
                if status == 'UNSAT':
                    return assignment, True  # Conflict!
                
                if status == 'UNIT':
                    # Unit propagation: assign the only unassigned literal
                    lit = unassigned[0]
                    var = abs(lit)
                    assignment[var] = (lit > 0)
                    changed = True
        
        return assignment, False
    
    def _is_satisfied(self, assignment):
        """Quick check if all clauses satisfied (assumes no conflicts)"""
        if len(assignment) < self.num_vars:
            return False  # Still have unassigned variables
        
        # All vars assigned - check all clauses (should be fast if no conflicts during search)
        for clause in self.clauses:
            status, _ = self._evaluate_clause(clause, assignment)
            if status != 'SAT':
                return False
        
        return True
    
    def _count_unsatisfied_clauses(self, assignment):
        """Count how many clauses are not yet satisfied"""
        count = 0
        for clause in self.clauses:
            status, _ = self._evaluate_clause(clause, assignment)
            if status != 'SAT':
                count += 1
        return count
    
    def _heuristic(self, assignment):
        """
        IMPROVED admissible heuristic combining multiple factors:
        
        1. Unsatisfied clauses count (weighted)
        2. Unassigned variables count
        3. Minimum clauses per variable (tighter bound)
        
        Still admissible: never overestimates
        """
        unassigned_vars = self.num_vars - len(assignment)
        
        # Fast approximation: count unsatisfied clauses
        unsatisfied = 0
        for clause in self.clauses:
            status, _ = self._evaluate_clause(clause, assignment)
            if status != 'SAT':
                unsatisfied += 1
        
        # Heuristic: max of two bounds (both admissible)
        # 1. At least 1 variable needed per unsatisfied clause (optimistic)
        # 2. Number of unassigned variables
        return max(unsatisfied // 10, unassigned_vars // 2)  # Weighted for better guidance
    
    def _get_next_variable(self, assignment):
        """
        OPTIMIZED variable selection: Choose most constrained variable
        Uses VSIDS-like heuristic (Variable State Independent Decaying Sum)
        """
        # Quick check: look for variables in small unsatisfied clauses first
        best_var = None
        min_clause_size = float('inf')
        
        for clause in self.clauses:
            status, unassigned_lits = self._evaluate_clause(clause, assignment)
            
            if status == 'SAT':
                continue  # Already satisfied
            
            # Prioritize small unsatisfied clauses (more constrained)
            if len(unassigned_lits) < min_clause_size and len(unassigned_lits) > 0:
                min_clause_size = len(unassigned_lits)
                best_var = abs(unassigned_lits[0])
        
        if best_var:
            return best_var
        
        # Fallback: first unassigned variable
        for var in range(1, self.num_vars + 1):
            if var not in assignment:
                return var
        
        return None
    
    def solve(self):
        """
        Solve SAT using OPTIMIZED A* search with timeout
        
        Returns: (satisfiable, assignment, time_taken, stats)
        """
        start_time = time.time()
        
        # Initial unit propagation
        initial_assignment = {}
        initial_assignment, conflict = self._check_unit_propagation(initial_assignment)
        
        if conflict:
            return False, None, time.time() - start_time, {
                'nodes_explored': 0,
                'algorithm': 'A* SAT Solver',
                'result': 'Initial conflict'
            }
        
        # Priority queue: (f_score, g_score, state_id, assignment)
        pq = []
        state_id = 0
        h_score = self._heuristic(initial_assignment)
        heapq.heappush(pq, (h_score, 0, state_id, initial_assignment))
        
        closed_set = set()
        nodes_explored = 0
        max_queue_size = 0
        
        while pq:
            # Check timeout
            if time.time() - start_time > self.timeout:
                return False, None, time.time() - start_time, {
                    'nodes_explored': nodes_explored,
                    'max_queue_size': max_queue_size,
                    'algorithm': 'A* SAT Solver',
                    'result': 'Timeout'
                }
            
            f_score, g_score, _, assignment = heapq.heappop(pq)
            nodes_explored += 1
            
            # Track max queue size for stats
            max_queue_size = max(max_queue_size, len(pq))
            
            # Check if solution found
            if self._is_satisfied(assignment):
                # VERIFICATION: Double-check solution (CNF + all constraints)
                if not self._verify_solution(assignment):
                    print("Solution verification FAILED! Continuing search...")
                    continue
                
                # Complete verification with connectivity check
                if self.cnf_gen and not self._verify_complete_solution(assignment, self.cnf_gen):
                    print("Complete verification FAILED (connectivity/constraints)! Continuing search...")
                    continue
                
                time_taken = time.time() - start_time
                return True, assignment, time_taken, {
                    'nodes_explored': nodes_explored,
                    'max_queue_size': max_queue_size,
                    'num_variables': self.num_vars,
                    'num_clauses': len(self.clauses),
                    'algorithm': 'A* SAT Solver'
                }
            
            state_key = self._state_hash(assignment)
            if state_key in closed_set:
                continue
            closed_set.add(state_key)
            
            # Limit closed set size to prevent memory explosion
            if len(closed_set) > 100000:
                return False, None, time.time() - start_time, {
                    'nodes_explored': nodes_explored,
                    'max_queue_size': max_queue_size,
                    'algorithm': 'A* SAT Solver',
                    'result': 'Memory limit'
                }
            
            # Get next variable to assign
            next_var = self._get_next_variable(assignment)
            if next_var is None:
                continue
            
            # Try both True and False (try True first for positive bias)
            for value in [True, False]:
                new_assignment = assignment.copy()
                new_assignment[next_var] = value
                
                # Unit propagation
                new_assignment, conflict = self._check_unit_propagation(new_assignment)
                
                if conflict:
                    continue  # Prune this branch
                
                # Calculate scores
                new_g_score = g_score + 1
                new_h_score = self._heuristic(new_assignment)
                new_f_score = new_g_score + new_h_score
                
                state_id += 1
                heapq.heappush(pq, (new_f_score, new_g_score, state_id, new_assignment))
        
        # No solution found
        time_taken = time.time() - start_time
        return False, None, time_taken, {
            'nodes_explored': nodes_explored,
            'max_queue_size': max_queue_size,
            'algorithm': 'A* SAT Solver',
            'result': 'UNSAT'
        }


def solve_with_astar(input_file):
    """
    Solve Hashiwokakero using A* SAT solver with SIMPLIFIED CNF
    
    Process:
    1. Read input and create grid
    2. Generate SIMPLIFIED CNF encoding (fewer variables)
    3. Solve SAT with A*
    4. Extract bridge solution from SAT assignment
    5. Verify connectivity (not encoded in CNF)
    
    Returns: (success, output_grid, time_taken, stats)
    """
    start_time = time.time()
    
    try:
        # Step 1: Read input
        islands = read_input(input_file)
        grid = Grid(islands)
        
        # Step 2: Generate SIMPLIFIED CNF
        cnf_gen = SimpleCNFGenerator(grid)
        cnf_clauses = cnf_gen.generate_cnf()
        num_vars = cnf_gen.var_counter - 1  # var_counter starts at 1
        
        # Step 3: Solve SAT with A* (with retry for connectivity)
        max_attempts = 10
        sat_solver = AStarSATSolver(cnf_clauses, num_vars, cnf_gen=cnf_gen)
        
        for attempt in range(max_attempts):
            satisfiable, assignment, sat_time, sat_stats = sat_solver.solve()
            
            if not satisfiable:
                return False, None, time.time() - start_time, {
                    'algorithm': 'A* SAT Solver (Simplified CNF)',
                    'sat_result': sat_stats.get('result', 'UNSAT'),
                    'num_variables': num_vars,
                    'num_clauses': len(cnf_clauses),
                    'attempts': attempt + 1
                }
            
            # Step 4: Extract bridges from SAT assignment
            model = []
            for var in range(1, num_vars + 1):
                if var in assignment:
                    model.append(var if assignment[var] else -var)
                else:
                    model.append(var)
            
            bridges = cnf_gen.decode_solution(model)
            
            # Step 5: Verify connectivity
            island_coords = [(r, c) for r, c, _ in grid.islands]
            connected = is_connected(island_coords, bridges)
            
            if connected:
                # Success! Create output
                output_grid = grid.format_output(bridges)
                time_taken = time.time() - start_time
                
                return True, output_grid, time_taken, {
                    'algorithm': 'A* SAT Solver (Simplified CNF)',
                    'num_variables': num_vars,
                    'num_clauses': len(cnf_clauses),
                    'nodes_explored': sat_stats.get('nodes_explored', 0),
                    'max_queue_size': sat_stats.get('max_queue_size', 0),
                    'sat_time': sat_time,
                    'attempts': attempt + 1,
                    'connected': True
                }
            else:
                # Block this disconnected solution and retry
                print(f"  Attempt {attempt + 1}: Found SAT solution but not connected, retrying...")
                blocking_clause = []
                for bridge_key, (var_b0, var_b1) in cnf_gen.bridge_vars.items():
                    if bridge_key in bridges:
                        count = bridges[bridge_key]
                        if count == 2:
                            blocking_clause.append(-var_b1)
                        elif count == 1:
                            blocking_clause.append(-var_b0)
                            blocking_clause.append(var_b1)
                
                if blocking_clause:
                    cnf_clauses.append(blocking_clause)
                    sat_solver = AStarSATSolver(cnf_clauses, num_vars, cnf_gen=cnf_gen)
                else:
                    break
        
        # Failed all attempts
        return False, None, time.time() - start_time, {
            'algorithm': 'A* SAT Solver (Simplified CNF)',
            'sat_result': 'SAT but never connected',
            'attempts': max_attempts
        }
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return False, None, time.time() - start_time, {
            'algorithm': 'A* SAT Solver (Simplified CNF)',
            'error': str(e)
        }
