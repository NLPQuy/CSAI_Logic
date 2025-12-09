# Project 02: Hashiwokakero Solver
## CSC14003 - Introduction to Artificial Intelligence

---

## 📋 Overview

**Hashiwokakero** (also known as **Bridges** or **Hashi**) is a logic puzzle that challenges players to connect numbered islands with bridges while following specific rules. Published by Nikoli, this puzzle is known as **Ai-Ki-Ai** in France, Denmark, the Netherlands, and Belgium.

In this project, you will develop a **Hashiwokakero solver** using **Conjunctive Normal Form (CNF)** logic to connect all islands by drawing bridges between them.

---

## 🎮 Game Rules

The puzzle is played on a rectangular grid where:
- Some cells contain **encircled numbers from 1 to 8** (these are the "islands")
- The rest of the cells are **empty**

### Bridge Constraints:
1. ✅ Bridges must **begin and end at distinct islands**, traveling in a straight line
2. ✅ Bridges must **not cross** any other bridges or islands
3. ✅ Bridges may only run **perpendicularly** (horizontal or vertical)
4. ✅ **At most two bridges** can connect a pair of islands
5. ✅ The **number of bridges** connected to each island must match the number on that island
6. ✅ All bridges must connect the islands into a **single connected group**

---

## 🎯 Project Description

### Solution Steps:

1. **Define Logical Variables**: Assign a logical variable to each cell of the matrix

2. **(Report)** **Formulate CNF Constraints**: Write constraints for cells containing numbers to obtain a set of constraint clauses in CNF (remove duplicate clauses)

3. **(Implement)** **Automate CNF Generation**: Generate CNFs automatically

4. **(Implement)** **Solve Using PySAT**: Use the `pysat` library to find the value for each variable and infer the result

5. **(Implement)** **Apply A* Search Algorithm**: Apply A* to solve the CNF

6. **(Implement)** **Compare with Other Methods**: Program brute-force and backtracking algorithms to compare their speed and performance with A*

---

## 📥 Input Format

Create at least **10 different input files** named: `input-01.txt`, `input-02.txt`, ..., `input-10.txt`

### Example Input (`input-01.txt`):
```
0,2,0,5,0,0,2
0,0,0,0,0,0,0
4,0,2,0,2,0,4
0,0,0,0,0,0,0
0,1,0,5,0,2,0
0,0,0,0,0,0,0
4,0,0,0,0,0,3
```

Where:
- `0` = empty space
- Numbers (1-8) = islands

---

## 📤 Output Format

### Example Output:
```
["0","2","=","5","−","−","2"]
["0","0","0","$","0","0","|"]
["4","=","2","$","2","=","4"]
["$","0","0","$","0","0","|"]
["$","1","−","5","=","2","|"]
["$","0","0","0","0","0","|"]
["4","=","=","=","=","=","3"]
```

### Symbol Meanings:
- `|` = one vertical bridge
- `$` = two vertical bridges
- `-` = one horizontal bridge
- `=` = two horizontal bridges

---

## 💻 Technical Requirements

### Programming Language:
- **Python 3.7 or later**
- You may use supporting libraries
- **Main search algorithms must be implemented by you**

### Required Implementations:
1. ✅ CNF generation automation
2. ✅ PySAT solver integration
3. ✅ A* search algorithm (without library)
4. ✅ Brute-force algorithm
5. ✅ Backtracking algorithm

---

## 📊 Assessment Criteria

| No | Criteria | Score |
|----|----------|-------|
| 1 | Solution description: Correct logical principles for generating CNFs | 30% |
| 2 | Generate CNFs automatically | 10% |
| 3 | Use PySAT library to solve CNFs correctly | 10% |
| 4 | Implement A* to solve CNFs without library | 10% |
| 5 | Implement brute-force and backtracking for comparison | 10% |
| 6 | Documentation and analysis (detailed report, test cases, performance comparison) | 30% |

---

## 📝 Report Requirements

Your report must include:

1. ✅ **Member Information**: Student IDs, full names, etc.
2. ✅ **Work Assignment Table**: Tasks assigned to each member with completion rates
3. ✅ **Self-evaluation** of project requirements
4. ✅ **Detailed Algorithm Explanation**:
   - Implementation process
   - Heuristic functions
   - Illustrative images and diagrams
   - **DO NOT PUT TOO MUCH SOURCE CODE**
5. ✅ **Test Cases and Results**:
   - Memory usage
   - Time complexity
   - Challenges faced
   - Algorithm comparison
6. ✅ **At least 10 test cases** with different sizes:
   - 7×7, 9×9, 11×11, 13×13, 17×17, 20×20
7. ✅ **References** (if any)
8. ✅ Well-formatted PDF (no cut-off figures)

---

## 🎥 Demonstration Videos

- Record your program running with test cases
- Upload to **YouTube** or **Google Drive**
- Include **public URLs** in the report
- Show: code compilation/running → key execution steps

---

## 📁 Project Structure

```
StudentID1_StudentID2_...
│
├── Docs/
│   ├── Report.pdf
│   ├── References_01.pdf
│   ├── References_02.pdf
│   └── ...
│
└── Source/
    ├── Inputs/
    │   ├── input-01.txt
    │   ├── input-02.txt
    │   └── ...
    │
    ├── Outputs/
    │
    ├── helper_01.py
    ├── helper_02.py
    ├── main.py
    ├── requirements.txt    # libraries to install
    ├── README.txt          # how to run source code
    └── ...
```

---

## 📦 Submission Guidelines

1. **Compress** your project as `.zip`, `.rar`, or `.7z`
2. **Name format**: `StudentID1_StudentID2_...`
3. If file size > 25MB:
   - Compress report and source code
   - Upload test cases to Google Drive with shared link

---

## ⚠️ Important Notices

1. 👥 **GROUP ASSIGNMENT**: 4 members per group
2. ⏱️ **Duration**: Approximately 3 weeks
3. 🚫 **Plagiarism**: Any plagiarism, tricks, or lies = **0 points for the course**

---

## 📚 Recommended Libraries

- `pysat` - SAT solver library
- Standard Python libraries for file I/O, time measurement, etc.

---

## 🚀 Getting Started

1. Clone/download this repository
2. Install required libraries: `pip install -r requirements.txt`
3. Run the main program: `python main.py`
4. Check the `Outputs/` folder for results

---

## 📧 Contact

**Course**: CSC14003 - Introduction to Artificial Intelligence  
**Institution**: University of Science - Faculty of Information Technology  
**Project Due**: March 15, 2025

---

**Good luck with your project! 🎯**
