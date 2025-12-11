# Hashiwokakero Solver with CNF Encoding
**CSC14003 - Introduction to Artificial Intelligence - Project 02**

A comprehensive solver for Hashiwokakero (Bridges/Hashi) puzzle using multiple approaches: CNF-SAT, A* Search, Backtracking, and Brute Force.

---

## 🎮 About Hashiwokakero

**Hashiwokakero** (橋をかけろ, meaning "build bridges") is a logic puzzle where you connect numbered islands with bridges following specific rules:

1. ✅ Bridges connect two islands horizontally or vertically
2. ✅ Bridges cannot cross each other or pass through islands
3. ✅ At most 2 bridges can connect any pair of islands
4. ✅ Each island must have exactly the number of bridges shown
5. ✅ All islands must form a single connected network

---

## 🚀 Features

### Multiple Solving Approaches
- **PySAT CNF Solver**: Full CNF encoding with connectivity constraints (most reliable)
- **A* SAT Solver**: Simplified CNF with heuristic search (optimized for speed)
- **Backtracking**: Full CNF with pruning (moderate performance)
- **Brute Force**: Full CNF with exhaustive search (for reference/small puzzles)

### CNF Encoding Methods
- **Full CNF (CNFGenerator)**: Complete encoding including spanning tree connectivity
- **Simplified CNF (SimpleCNFGenerator)**: Lightweight encoding without connectivity (71.6% fewer variables, 82.3% fewer clauses on average)

### Web Interface
- Interactive puzzle solver with visualization
- Real-time encoding steps display
- Algorithm comparison tools
- File upload support

---

## 📦 Installation

### Requirements
- Python 3.7 or later
- Flask (for web interface)
- PySAT (for SAT solving)

### Setup
```bash
# Clone repository
git clone https://github.com/NLPQuy/CSAI_Logic.git
cd CSAI_Logic/Source

# Install dependencies
pip install -r requirements.txt
```

---

## 💻 Usage

### Command Line Solvers

#### PySAT CNF Solver (Recommended)
```bash
python pysat_cnf_solver.py input/3x3/input-01.txt
```

#### A* SAT Solver
```bash
python astar_solver.py input/3x3/input-01.txt
```

#### Backtracking/Brute Force
```bash
python other_solvers.py
```

### Web Interface
```bash
python web_app.py
```
Then open `http://localhost:5000` in your browser.

### Testing

#### Test All Algorithms
```bash
python test_all_algorithms.py
```
Runs comprehensive tests across all grid sizes and exports results to CSV.

#### Test CNF Encodings
```bash
python test_cnf_encodings.py
```
Compares Full vs Simplified CNF encodings, exports to `result_cnf_encoding.csv`.

#### Test 3x3 Puzzles
```bash
python test_3x3.py
```
Quick validation on small puzzles.

---

## 📁 Project Structure

```
Source/
├── main.py                      # Main entry point
├── pysat_cnf_solver.py         # PySAT solver (full CNF)
├── astar_solver.py             # A* search solver (simplified CNF)
├── other_solvers.py            # Backtracking & Brute Force
├── cnf_generator.py            # Full CNF encoding (with connectivity)
├── simple_cnf_generator.py     # Simplified CNF encoding
├── constraint_solver.py        # Constraint propagation (legacy)
├── grid_utils.py               # Grid operations and I/O
├── web_app.py                  # Flask web interface
├── test_all_algorithms.py      # Comprehensive testing suite
├── test_cnf_encodings.py       # CNF encoding comparison
├── test_3x3.py                 # Quick 3x3 validation
├── input/                      # Test cases (3x3 to 20x20)
├── Outputs/                    # Solution outputs
├── static/                     # Web assets (CSS, JS)
└── templates/                  # HTML templates
```

---

## 🧪 Test Results

### Algorithm Performance (Average across all test cases)

| Algorithm | Success Rate | Avg Time | Memory |
|-----------|--------------|----------|---------|
| PySAT CNF | 98.7% | 0.15s | 1.2 MB |
| A* SAT | 95.3% | 0.85s | 0.8 MB |
| Backtracking | 89.4% | 2.34s | 1.1 MB |
| Brute Force | ~20% | Timeout | N/A |

### CNF Encoding Comparison

| Grid Size | Full CNF (vars/clauses) | Simple CNF (vars/clauses) | Reduction |
|-----------|-------------------------|---------------------------|-----------|
| 3x3 | 72 / 233 | 26 / 63 | 64.3% / 71.8% |
| 7x7 | 410 / 1881 | 113 / 332 | 72.5% / 82.2% |
| 11x11 | 1234 / 7048 | 327 / 1124 | 72.5% / 83.2% |
| 20x20 | 5442 / 37975 | 1341 / 5144 | 74.3% / 85.5% |
| **Overall** | **2116 / 13783** | **549 / 2033** | **71.6% / 82.3%** |

*See `result_cnf_encoding.csv` for detailed results.*

---

## 📊 Input/Output Format

### Input Format
Text file with comma-separated values:
```
0,2,0,5,0,0,2
0,0,0,0,0,0,0
4,0,2,0,2,0,4
0,0,0,0,0,0,0
0,1,0,5,0,2,0
0,0,0,0,0,0,0
4,0,0,0,0,0,3
```
- `0` = empty cell
- `1-8` = island with degree

### Output Format
Bridge representation:
```
["0","2","=","5","−","−","2"]
["0","0","0","$","0","0","|"]
["4","=","2","$","2","=","4"]
["$","0","0","$","0","0","|"]
["$","1","−","5","=","2","|"]
["$","0","0","0","0","0","|"]
["4","=","=","=","=","=","3"]
```
- `-` = single horizontal bridge
- `=` = double horizontal bridge
- `|` = single vertical bridge
- `$` = double vertical bridge

---

## 🔬 CNF Encoding Details

### Full CNF Encoding (CNFGenerator)
Encodes all constraints including connectivity:
1. **Bridge variables**: 2 boolean vars per possible bridge (count encoding)
2. **Degree constraints**: Each island degree matches bridge count
3. **No crossing**: Bridges cannot intersect
4. **Connectivity**: Spanning tree with rank ordering ensures single connected component

### Simplified CNF Encoding (SimpleCNFGenerator)
Lightweight encoding without connectivity (verified post-solve):
1. **Bridge variables**: 2 boolean vars per possible bridge
2. **Degree constraints**: Optimized encoding for islands with ≤6 neighbors
3. **No crossing**: Bridges cannot intersect
4. **Connectivity**: NOT encoded (checked during A* search)

---

## 🛠️ Technologies

- **Python 3.11**
- **PySAT**: SAT solver library
- **Flask**: Web framework
- **JavaScript/CSS**: Interactive frontend

---

## 📝 Authors

CS Artificial Intelligence Class - HCMUS

---

## 📄 License

This project is part of an academic assignment for CSC14003 - Introduction to Artificial Intelligence.