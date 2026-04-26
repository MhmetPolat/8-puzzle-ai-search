import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import time
import heapq
import itertools
import random
from typing import List, Tuple, Dict, Any, Optional, Generator

# =====================================================================
# PART I & III: DATA REPRESENTATION & SUCCESSOR FUNCTION
# =====================================================================

def find_blank(state: List[int]) -> int:
    """Finds and returns the index of the blank tile (0)."""
    return state.index(0)

def successors(state: List[int]) -> List[List[int]]:
    """Generates all possible legal moves dynamically for any L x L grid."""
    possible_states = [] 
    L = int(len(state) ** 0.5) 
    blank_idx = find_blank(state) 

    # MOVE UP
    if blank_idx >= L: 
        new_state = state.copy()
        new_state[blank_idx], new_state[blank_idx - L] = new_state[blank_idx - L], new_state[blank_idx]
        possible_states.append(new_state)

    # MOVE DOWN
    if blank_idx < len(state) - L:
        new_state = state.copy()
        new_state[blank_idx], new_state[blank_idx + L] = new_state[blank_idx + L], new_state[blank_idx]
        possible_states.append(new_state)
    
    # MOVE LEFT
    if blank_idx % L != 0:
        new_state = state.copy()
        new_state[blank_idx], new_state[blank_idx - 1] = new_state[blank_idx - 1], new_state[blank_idx]
        possible_states.append(new_state)

    # MOVE RIGHT
    if blank_idx % L != L - 1:
        new_state = state.copy()
        new_state[blank_idx], new_state[blank_idx + 1] = new_state[blank_idx + 1], new_state[blank_idx]
        possible_states.append(new_state)

    return possible_states


# =====================================================================
# PART VII: HEURISTIC FUNCTIONS
# =====================================================================

def heuristic_misplaced(state: List[int], goal_state: List[int]) -> int:
    """Counts tiles that are not in their correct goal positions (excluding 0)."""
    return sum(1 for c, g in zip(state, goal_state) if c != 0 and c != g)

def heuristic_manhattan(state: List[int], goal_state: List[int]) -> int:
    """Calculates the total Manhattan distance of tiles from their goal positions."""
    L = int(len(state) ** 0.5) 
    total_dist = 0
    for current_idx, tile in enumerate(state): 
        if tile != 0: 
            goal_idx = goal_state.index(tile) 
            current_row, current_col = current_idx // L, current_idx % L
            goal_row, goal_col = goal_idx // L, goal_idx % L
            total_dist += abs(current_row - goal_row) + abs(current_col - goal_col)
    return total_dist


# =====================================================================
# PART IV, V, VI, VII: SEARCH GENERATORS (For Live GUI Updates)
# =====================================================================
# Note: Using 'yield' instead of 'return' allows the GUI to update 
# in real-time during the search process without freezing.

def bfs_generator(start_state: List[int], goal_state: List[int]) -> Generator[Dict[str, Any], None, None]:
    nodes_expanded = 0
    explored_set = set()
    frontier = [(start_state, 0, [start_state])] 

    while frontier:
        current_state, depth, path = frontier.pop(0) 
        nodes_expanded += 1
        
        # Yield the current exploring state to the GUI
        yield {"status": "searching", "state": current_state, "nodes": nodes_expanded, "depth": depth}

        if current_state == goal_state:
            yield {"status": "success", "path": path, "nodes": nodes_expanded, "depth": depth}
            return

        state_tuple = tuple(current_state)
        if state_tuple not in explored_set:
            explored_set.add(state_tuple)
            for next_state in successors(current_state):
                frontier.append((next_state, depth + 1, path + [next_state]))
                
    yield {"status": "failed", "nodes": nodes_expanded}

def dfs_limited_generator(start_state: List[int], goal_state: List[int], limit: int, total_nodes: int) -> Generator[Dict[str, Any], None, None]:
    explored_set = set()
    frontier = [(start_state, 0, [start_state])] 

    while frontier:
        current_state, depth, path = frontier.pop() 
        total_nodes += 1
        
        yield {"status": "searching", "state": current_state, "nodes": total_nodes, "depth": depth}

        if current_state == goal_state:
            yield {"status": "success", "path": path, "nodes": total_nodes, "depth": depth}
            return

        if depth == limit:
            continue

        state_tuple = tuple(current_state)
        if state_tuple not in explored_set:
            explored_set.add(state_tuple)
            for next_state in successors(current_state):
                frontier.append((next_state, depth + 1, path + [next_state]))
                
    yield {"status": "limit_reached", "nodes": total_nodes}

def ids_generator(start_state: List[int], goal_state: List[int]) -> Generator[Dict[str, Any], None, None]:
    total_nodes = 0
    for depth_limit in range(100): 
        for step in dfs_limited_generator(start_state, goal_state, depth_limit, total_nodes):
            total_nodes = step["nodes"]
            if step["status"] in ["success", "searching"]:
                yield step
            if step["status"] == "success":
                return
    yield {"status": "failed", "nodes": total_nodes}

def a_star_generator(start_state: List[int], goal_state: List[int], h_func) -> Generator[Dict[str, Any], None, None]:
    counter = itertools.count()
    nodes_expanded = 0
    explored_set = set()
    
    initial_h = h_func(start_state, goal_state)
    frontier = [(initial_h, next(counter), 0, start_state, [start_state])] 

    while frontier:
        f_cost, _, g_cost, current_state, path = heapq.heappop(frontier)
        nodes_expanded += 1

        yield {"status": "searching", "state": current_state, "nodes": nodes_expanded, "depth": g_cost}

        if current_state == goal_state:
            yield {"status": "success", "path": path, "nodes": nodes_expanded, "depth": g_cost}
            return

        state_tuple = tuple(current_state)
        if state_tuple not in explored_set:
            explored_set.add(state_tuple)
            for next_state in successors(current_state):
                new_g_cost = g_cost + 1
                h_cost = h_func(next_state, goal_state)
                total_f_cost = new_g_cost + h_cost 
                heapq.heappush(frontier, (total_f_cost, next(counter), new_g_cost, next_state, path + [next_state]))
                
    yield {"status": "failed", "nodes": nodes_expanded}


# =====================================================================
# PART II: FRONTEND (GUI) IMPLEMENTATION
# =====================================================================

class PuzzleGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("N-Puzzle AI Search Visualizer")
        self.root.geometry("900x700")
        self.root.configure(bg="#ecf0f1")
        
        # State Variables
        self.state: List[int] = []
        self.goal_state: List[int] = []
        self.L: int = 0
        
        # Generator and Animation Variables
        self.search_generator = None
        self.is_playing = False
        self.solution_path = []
        
        self.setup_ui()
        self.generate_random_state(3)

    def setup_ui(self):
        # Left Panel (Grid)
        self.board_frame = tk.Frame(self.root, bg="#2c3e50", bd=10, relief="sunken")
        self.board_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Right Panel (Controls)
        self.control_frame = tk.Frame(self.root, width=350, bg="#ecf0f1")
        self.control_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=20, pady=20)
        
        # 1. Input & Initial State Controls
        tk.Label(self.control_frame, text="1. Puzzle Setup", font=("Arial", 12, "bold"), bg="#ecf0f1").pack(anchor="w", pady=(0,5))
        
        btn_frame = tk.Frame(self.control_frame, bg="#ecf0f1")
        btn_frame.pack(fill=tk.X, pady=5)
        tk.Button(btn_frame, text="Random 3x3", command=lambda: self.generate_random_state(3)).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)
        tk.Button(btn_frame, text="Random 4x4", command=lambda: self.generate_random_state(4)).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)
        tk.Button(self.control_frame, text="Load from File (.txt)", command=self.load_from_file).pack(fill=tk.X, pady=5)
        
        # 2. Algorithm Selection
        tk.Label(self.control_frame, text="2. Algorithm", font=("Arial", 12, "bold"), bg="#ecf0f1").pack(anchor="w", pady=(15,5))
        self.algo_var = tk.StringVar(value="A* (Manhattan)")
        algos = ["Breadth-First Search", "Depth-First Search (IDS)", "A* (Misplaced Tiles)", "A* (Manhattan)"]
        self.algo_dropdown = ttk.Combobox(self.control_frame, textvariable=self.algo_var, values=algos, state="readonly", font=("Arial", 10))
        self.algo_dropdown.pack(fill=tk.X, pady=5)

        self.algo_dropdown.bind("<<ComboboxSelected>>", lambda e: self.cancel_search())
        
        # 3. Live Metrics (Nodes & Depth)
        self.metrics_frame = tk.Frame(self.control_frame, bg="#bdc3c7", bd=2, relief="groove")
        self.metrics_frame.pack(fill=tk.X, pady=15, ipadx=5, ipady=5)
        self.lbl_nodes = tk.Label(self.metrics_frame, text="Nodes Expanded: 0", font=("Consolas", 11, "bold"), bg="#bdc3c7")
        self.lbl_nodes.pack(anchor="w")
        self.lbl_depth = tk.Label(self.metrics_frame, text="Current Depth: 0", font=("Consolas", 11), bg="#bdc3c7")
        self.lbl_depth.pack(anchor="w")
        
        # 4. Search Execution Controls
        tk.Label(self.control_frame, text="3. Execution Controls", font=("Arial", 12, "bold"), bg="#ecf0f1").pack(anchor="w", pady=(5,5))
        
        exec_frame1 = tk.Frame(self.control_frame, bg="#ecf0f1")
        exec_frame1.pack(fill=tk.X, pady=2)
        self.btn_step = tk.Button(exec_frame1, text="Single Step", bg="#3498db", fg="white", font=("Arial", 10, "bold"), command=self.single_step)
        self.btn_step.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2, ipady=4)
        
        self.btn_play = tk.Button(exec_frame1, text="Auto Play", bg="#27ae60", fg="white", font=("Arial", 10, "bold"), command=self.toggle_play)
        self.btn_play.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2, ipady=4)
        
        exec_frame2 = tk.Frame(self.control_frame, bg="#ecf0f1")
        exec_frame2.pack(fill=tk.X, pady=2)
        self.btn_cancel = tk.Button(exec_frame2, text="Cancel Search", bg="#c0392b", fg="white", font=("Arial", 10, "bold"), state=tk.DISABLED, command=self.cancel_search)
        self.btn_cancel.pack(fill=tk.X, padx=2, ipady=4)

        # 5. Speed Slider
        tk.Label(self.control_frame, text="Animation Speed:", font=("Arial", 10), bg="#ecf0f1").pack(anchor="w", pady=(10,0))
        self.speed_slider = tk.Scale(self.control_frame, from_=0, to=500, orient=tk.HORIZONTAL, bg="#ecf0f1", showvalue=False)
        self.speed_slider.set(50) # Default 50ms delay
        self.speed_slider.pack(fill=tk.X)

        # Status Log
        self.log_text = tk.Text(self.control_frame, height=8, width=35, state=tk.DISABLED, bg="#fff", font=("Consolas", 9))
        self.log_text.pack(fill=tk.BOTH, expand=True, pady=10)

    def log(self, message: str):
        """Prints messages to the GUI log window."""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def draw_board(self, state: List[int]):
        """Renders the current puzzle state on the screen."""
        for widget in self.board_frame.winfo_children():
            widget.destroy()
            
        self.L = int(len(state) ** 0.5)
        for i in range(self.L):
            self.board_frame.grid_rowconfigure(i, weight=1)
            self.board_frame.grid_columnconfigure(i, weight=1)
            for j in range(self.L):
                idx = i * self.L + j
                val = state[idx]
                
                if val == 0:
                    lbl = tk.Label(self.board_frame, text="", bg="#34495e", relief="ridge", borderwidth=2)
                else:
                    lbl = tk.Label(self.board_frame, text=str(val), bg="#3498db", fg="white", font=("Helvetica", 32, "bold"), relief="raised", borderwidth=4)
                
                lbl.grid(row=i, column=j, sticky="nsew", padx=4, pady=4)
        
        self.root.update_idletasks()

    def update_metrics(self, nodes: int, depth: int):
        """Updates the live metrics panel."""
        self.lbl_nodes.config(text=f"Nodes Expanded: {nodes}")
        self.lbl_depth.config(text=f"Current Depth: {depth}")

    def generate_random_state(self, L: int):
        """Generates a solvable random state by reverse-moving from the goal."""
        self.cancel_search()
        self.goal_state = list(range(1, L*L)) + [0]
        state = self.goal_state.copy()
        
        scramble_moves = (L * L) * 6 
        for _ in range(scramble_moves):
            valid_moves = successors(state)
            state = random.choice(valid_moves)
            
        self.state = state
        self.draw_board(self.state)
        self.update_metrics(0, 0)
        self.log(f"--- Generated {L}x{L} Puzzle ---")

    def load_from_file(self):
        """Loads a starting state from a text file."""
        filepath = filedialog.askopenfilename(filetypes=[("Text Files", "*.txt")])
        if not filepath: return
        
        try:
            with open(filepath, 'r') as file:
                data = file.read().strip().replace(',', ' ')
                loaded_state = [int(x) for x in data.split()]
                
                L = int(len(loaded_state) ** 0.5)
                if L * L != len(loaded_state):
                    raise ValueError("List length is not a perfect square.")
                
                self.cancel_search()
                self.state = loaded_state
                self.goal_state = list(range(1, L*L)) + [0]
                self.draw_board(self.state)
                self.update_metrics(0, 0)
                self.log(f"--- Loaded {L}x{L} from file ---")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load file:\n{e}")

    def init_search_generator(self):
        """Initializes the appropriate generator based on the selected algorithm."""

        self.solution_path = []     
        self.draw_board(self.state) 
        self.update_metrics(0, 0)   
        self.log("-" * 30)          
        
        algo = self.algo_var.get()
        if "Breadth" in algo:
            self.search_generator = bfs_generator(self.state, self.goal_state)
        elif "Depth" in algo or "Iterative" in algo:
            self.search_generator = ids_generator(self.state, self.goal_state)
        elif "Misplaced" in algo:
            self.search_generator = a_star_generator(self.state, self.goal_state, heuristic_misplaced)
        elif "Manhattan" in algo:
            self.search_generator = a_star_generator(self.state, self.goal_state, heuristic_manhattan)
            
        self.log(f"Started: {algo}")
        self.start_time = time.time()
        self.btn_cancel.config(state=tk.NORMAL)
        self.algo_dropdown.config(state=tk.DISABLED)

    def process_step(self, step_data: Dict[str, Any]):
        """Processes a single yielded step from the search generator."""
        status = step_data["status"]
        
        if status == "searching":
            self.draw_board(step_data["state"])
            self.update_metrics(step_data["nodes"], step_data["depth"])
            
        elif status == "success":
            end_time = time.time()
            self.solution_path = step_data["path"]
            self.draw_board(self.goal_state)
            self.update_metrics(step_data["nodes"], step_data["depth"])
            self.log(f"SUCCESS! Time: {end_time - self.start_time:.3f}s")
            self.log("To view the solution animation, click Auto Play.")
            self.search_generator = None
            self.is_playing = False
            self.btn_play.config(text="Auto Play", bg="#27ae60")
            self.algo_dropdown.config(state="readonly")
            self.btn_cancel.config(state=tk.DISABLED)
            
        elif status == "failed":
            self.log("Search failed. No solution exists.")
            self.cancel_search()

    def single_step(self):
        """Advances the search by exactly one node expansion."""
        self.is_playing = False
        self.btn_play.config(text="Auto Play", bg="#27ae60")
        
        if self.search_generator is None:
            self.init_search_generator()
            
        try:
            step_data = next(self.search_generator)
            self.process_step(step_data)
        except StopIteration:
            pass

    def toggle_play(self):
        """Toggles the continuous execution of the search (Auto Play / Pause)."""
        if self.search_generator is None and not self.solution_path:
            self.init_search_generator()
            
        self.is_playing = not self.is_playing
        
        if self.is_playing:
            self.btn_play.config(text="Pause", bg="#f39c12")
            if self.solution_path:
                self.play_solution_animation()
            else:
                self.auto_search_loop()
        else:
            self.btn_play.config(text="Auto Play", bg="#27ae60")

    def auto_search_loop(self):
        """Continuously pulls from the generator without freezing the GUI."""
        if not self.is_playing or self.search_generator is None:
            return
            
        try:
            step_data = next(self.search_generator)
            self.process_step(step_data)
            
            if self.search_generator is not None:
                delay = 500 - self.speed_slider.get()
                self.root.after(delay, self.auto_search_loop)
                
        except StopIteration:
            self.cancel_search()

    def play_solution_animation(self):
        """Plays the final winning path as an animation."""
        if not self.solution_path or not self.is_playing:
            return
            
        state = self.solution_path.pop(0)
        self.draw_board(state)
        
        if self.solution_path:
            delay = max(100, (500 - self.speed_slider.get()) * 1.5) # Frame rate
            self.root.after(delay, self.play_solution_animation)
        else:
            self.log("Animation finished.")
            self.is_playing = False
            self.btn_play.config(text="Auto Play", bg="#27ae60")

    def cancel_search(self):
        """Completely halts and resets the current search process."""
        self.search_generator = None
        self.is_playing = False
        self.solution_path = []
        self.btn_play.config(text="Auto Play", bg="#27ae60")
        self.btn_cancel.config(state=tk.DISABLED)
        self.algo_dropdown.config(state="readonly")
        self.log(">> Search Cancelled/Reset.")
        self.draw_board(self.state) # Reset board visually
        self.update_metrics(0, 0)


if __name__ == "__main__":
    root = tk.Tk()
    app = PuzzleGUI(root)
    root.mainloop()