import time
from grid_utils import Grid, read_input, is_connected
from simple_cnf_generator import SimpleCNFGenerator
import heapq


class AStarSATSolver:
    def __init__(self, cnf_clauses, num_vars, cnf_gen=None, timeout=10):
        self.clauses = cnf_clauses
        self.num_vars = num_vars
        self.cnf_gen = cnf_gen
        self.timeout = timeout
        
        self.clause_vars = [frozenset(abs(lit) for lit in clause) for clause in self.clauses]
        
        self.var_to_clauses = {v: [] for v in range(1, num_vars + 1)}
        for i, clause in enumerate(self.clauses):
            for lit in clause:
                self.var_to_clauses[abs(lit)].append(i)
        
    def _state_hash(self, assignment):
        return frozenset(assignment.items())
    
    def _verify_solution(self, assignment):
        for clause in self.clauses:
            clause_satisfied = False
            for lit in clause:
                var = abs(lit)
                if var not in assignment:
                    return False
                
                if (lit > 0 and assignment[var]) or (lit < 0 and not assignment[var]):
                    clause_satisfied = True
                    break
            
            if not clause_satisfied:
                return False
        
        return True
    
    def _verify_complete_solution(self, assignment, cnf_gen):
        if len(assignment) != self.num_vars:
            return False
        
        model = []
        for var in range(1, self.num_vars + 1):
            if var in assignment:
                model.append(var if assignment[var] else -var)
            else:
                return False
        
        bridges = cnf_gen.decode_solution(model)
        
        return cnf_gen.verify_solution(bridges)
    
    def _evaluate_clause(self, clause, assignment):
        unassigned = []
        
        for lit in clause:
            var = abs(lit)
            
            if var in assignment:
                if (lit > 0 and assignment[var]) or (lit < 0 and not assignment[var]):
                    return 'SAT', []
            else:
                unassigned.append(lit)
        
        if len(unassigned) == 0:
            return 'UNSAT', []
        elif len(unassigned) == 1:
            return 'UNIT', unassigned
        else:
            return 'UNKNOWN', unassigned
    
    def _check_unit_propagation(self, assignment):
        assignment = assignment.copy()
        changed = True
        
        while changed:
            changed = False
            
            for clause in self.clauses:
                status, unassigned = self._evaluate_clause(clause, assignment)
                
                if status == 'UNSAT':
                    return assignment, True
                
                if status == 'UNIT':
                    lit = unassigned[0]
                    var = abs(lit)
                    assignment[var] = (lit > 0)
                    changed = True
        
        return assignment, False
    
    def _is_satisfied(self, assignment):
        if len(assignment) < self.num_vars:
            return False
        
        for clause in self.clauses:
            status, _ = self._evaluate_clause(clause, assignment)
            if status != 'SAT':
                return False
        
        return True
    
    def _count_unsatisfied_clauses(self, assignment):
        count = 0
        for clause in self.clauses:
            status, _ = self._evaluate_clause(clause, assignment)
            if status != 'SAT':
                count += 1
        return count
    
    def _heuristic(self, assignment):
        unassigned_vars = self.num_vars - len(assignment)
        
        unsatisfied = 0
        for clause in self.clauses:
            status, _ = self._evaluate_clause(clause, assignment)
            if status != 'SAT':
                unsatisfied += 1
        
        return max(unsatisfied // 10, unassigned_vars // 2)
    
    def _get_next_variable(self, assignment):
        best_var = None
        min_clause_size = float('inf')
        
        for clause in self.clauses:
            status, unassigned_lits = self._evaluate_clause(clause, assignment)
            
            if status == 'SAT':
                continue
            
            if len(unassigned_lits) < min_clause_size and len(unassigned_lits) > 0:
                min_clause_size = len(unassigned_lits)
                best_var = abs(unassigned_lits[0])
        
        if best_var:
            return best_var
        
        for var in range(1, self.num_vars + 1):
            if var not in assignment:
                return var
        
        return None
    
    def solve(self):
        start_time = time.time()
        
        initial_assignment = {}
        initial_assignment, conflict = self._check_unit_propagation(initial_assignment)
        
        if conflict:
            return False, None, time.time() - start_time, {
                'nodes_explored': 0,
                'algorithm': 'A* SAT Solver',
                'result': 'Initial conflict'
            }
        
        pq = []
        state_id = 0
        h_score = self._heuristic(initial_assignment)
        heapq.heappush(pq, (h_score, 0, state_id, initial_assignment))
        
        closed_set = set()
        nodes_explored = 0
        max_queue_size = 0
        
        while pq:
            if time.time() - start_time > self.timeout:
                return False, None, time.time() - start_time, {
                    'nodes_explored': nodes_explored,
                    'max_queue_size': max_queue_size,
                    'algorithm': 'A* SAT Solver',
                    'result': 'Timeout'
                }
            
            f_score, g_score, _, assignment = heapq.heappop(pq)
            nodes_explored += 1
            
            max_queue_size = max(max_queue_size, len(pq))
            
            if self._is_satisfied(assignment):
                if not self._verify_solution(assignment):
                    print("Solution verification Failed! Continuing search...")
                    continue
                
                if self.cnf_gen and not self._verify_complete_solution(assignment, self.cnf_gen):
                    print("Complete verification Failed (connectivity/constraints)! Continuing search...")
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
            
            if len(closed_set) > 100000:
                return False, None, time.time() - start_time, {
                    'nodes_explored': nodes_explored,
                    'max_queue_size': max_queue_size,
                    'algorithm': 'A* SAT Solver',
                    'result': 'Memory limit'
                }
            
            next_var = self._get_next_variable(assignment)
            if next_var is None:
                continue
            
            for value in [True, False]:
                new_assignment = assignment.copy()
                new_assignment[next_var] = value
                
                new_assignment, conflict = self._check_unit_propagation(new_assignment)
                
                if conflict:
                    continue
                
                new_g_score = g_score + 1
                new_h_score = self._heuristic(new_assignment)
                new_f_score = new_g_score + new_h_score
                
                state_id += 1
                heapq.heappush(pq, (new_f_score, new_g_score, state_id, new_assignment))
        
        time_taken = time.time() - start_time
        return False, None, time_taken, {
            'nodes_explored': nodes_explored,
            'max_queue_size': max_queue_size,
            'algorithm': 'A* SAT Solver',
            'result': 'UNSAT'
        }


def solve_with_astar(input_file):
    start_time = time.time()
    
    try:
        islands = read_input(input_file)
        grid = Grid(islands)
        
        cnf_gen = SimpleCNFGenerator(grid)
        cnf_clauses = cnf_gen.generate_cnf()
        num_vars = cnf_gen.var_counter - 1
        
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
            
            model = []
            for var in range(1, num_vars + 1):
                if var in assignment:
                    model.append(var if assignment[var] else -var)
                else:
                    model.append(var)
            
            bridges = cnf_gen.decode_solution(model)
            
            island_coords = [(r, c) for r, c, _ in grid.islands]
            connected = is_connected(island_coords, bridges)
            
            if connected:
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
