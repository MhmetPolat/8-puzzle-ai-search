import time
import heapq

# =====================================================================
# PART I & III: DATA REPRESENTATION & SUCCESSOR FUNCTION
# =====================================================================

def find_blank(state):
    """
    Finds and returns the index of the blank tile (represented by 0) in the current state.
    """
    # 0 represents the empty space in our puzzle representation
    return state.index(0)

def successors(state):
    """
    Generates all possible legal moves from the current state.
    Works dynamically for any L x L puzzle size (e.g., 3x3, 4x4).
    """
    possible_states = [] 
    
    # Calculate the dimension (L) of the grid dynamically based on list length
    # For a 9-element list (8-puzzle), L will be 3. For a 16-element list, L will be 4.
    L = int(len(state) ** 0.5) 
    
    # Get the current 1D index of the blank space
    blank_idx = find_blank(state) 

    # 1. MOVE BLANK UP
    # The blank can move UP only if it is NOT in the top row.
    # Elements in the top row have indices less than L (e.g., 0, 1, 2 for a 3x3 grid).
    if blank_idx >= L: 
        new_state = state.copy() # Create a copy to avoid modifying the original state
        # Swap the blank with the tile directly above it (index - L)
        new_state[blank_idx], new_state[blank_idx - L] = new_state[blank_idx - L], new_state[blank_idx]
        possible_states.append(new_state)

    # 2. MOVE BLANK DOWN
    # The blank can move DOWN only if it is NOT in the bottom row.
    # Elements in the bottom row have indices >= (total_length - L).
    if blank_idx < len(state) - L:
        new_state = state.copy()
        # Swap the blank with the tile directly below it (index + L)
        new_state[blank_idx], new_state[blank_idx + L] = new_state[blank_idx + L], new_state[blank_idx]
        possible_states.append(new_state)
    
    # 3. MOVE BLANK LEFT
    # The blank can move LEFT only if it is NOT in the leftmost column.
    # Elements in the left column have indices perfectly divisible by L (remainder is 0).
    if blank_idx % L != 0:
        new_state = state.copy()
        # Swap the blank with the tile to its left (index - 1)
        new_state[blank_idx], new_state[blank_idx - 1] = new_state[blank_idx - 1], new_state[blank_idx]
        possible_states.append(new_state)

    # 4. MOVE BLANK RIGHT
    # The blank can move RIGHT only if it is NOT in the rightmost column.
    # Elements in the right column have indices where division by L leaves a remainder of L - 1.
    if blank_idx % L != L - 1:
        new_state = state.copy()
        # Swap the blank with the tile to its right (index + 1)
        new_state[blank_idx], new_state[blank_idx + 1] = new_state[blank_idx + 1], new_state[blank_idx]
        possible_states.append(new_state)

    return possible_states


# =====================================================================
# PART IV, V & VI: UNINFORMED (BLIND) SEARCH ALGORITHMS
# =====================================================================

def bfs(start_state, goal_state):
    """
    Breadth-First Search (BFS) Algorithm.
    Guarantees the shortest path but consumes high memory.
    """
    start_time = time.time() # Start the timer
    nodes_expanded = 0       # Counter for processed nodes
    explored_set = set()     # Set to keep track of visited states to avoid infinite loops
    
    # Frontier is a FIFO queue containing tuples of (state, depth/move_count)
    frontier = [(start_state, 0)] 

    while frontier:
        # Pop the first element from the queue (FIFO behavior for BFS)
        current_state, depth = frontier.pop(0) 
        nodes_expanded += 1

        # Check if we have reached the goal state
        if current_state == goal_state:
            end_time = time.time()
            return f"Goal Reached! Nodes expanded: {nodes_expanded}, Time: {end_time - start_time:.4f} sec, Moves: {depth}"

        # Convert state to a tuple so it can be hashed and added to a set
        state_tuple = tuple(current_state)
        
        # If the state hasn't been visited yet, explore its successors
        if state_tuple not in explored_set:
            explored_set.add(state_tuple)
            next_states = successors(current_state)
            
            # Add all valid next moves to the end of the queue, incrementing depth by 1
            for next_state in next_states:
                frontier.append((next_state, depth + 1))
        
    return "No solution found."

def depth_limited_dfs(start_state, goal_state, depth_limit):
    """
    Depth-Limited Search. Acts as the core engine for Iterative Deepening (IDS).
    Explores paths up to a specified depth limit.
    """
    nodes_expanded = 0
    explored_set = set()
    frontier = [(start_state, 0)] 

    while frontier:
        # Pop the LAST element from the queue (LIFO / Stack behavior for DFS)
        current_state, depth = frontier.pop() 
        nodes_expanded += 1

        if current_state == goal_state:
            # Return partial results to the main IDS function
            return f"Nodes expanded: {nodes_expanded}, Moves: {depth}"

        # THE CUTOFF: If the current depth reaches the limit, do not generate successors
        if depth == depth_limit:
            continue 

        state_tuple = tuple(current_state)
        if state_tuple not in explored_set:
            explored_set.add(state_tuple)
            next_states = successors(current_state)
            for next_state in next_states:
                frontier.append((next_state, depth + 1))
        
    return "No solution found"

def iterative_deepening_search(start_state, goal_state):
    """
    Iterative Deepening Search (IDS).
    Repeatedly runs depth-limited DFS with increasing depth limits to find the optimal path.
    """
    start_time = time.time()
    
    # Increment the depth limit from 0 up to an arbitrary maximum (e.g., 100)
    for depth_limit in range(100): 
        # Call the depth-limited DFS with the current limit
        result = depth_limited_dfs(start_state, goal_state, depth_limit)
        
        # If the inner DFS doesn't return "No solution found", we hit the goal!
        if result != "No solution found":
            end_time = time.time()
            return f"Goal Reached at Depth {depth_limit}! {result}, Total Time: {end_time - start_time:.4f} sec"
            
    return "No solution found up to depth 100."


# =====================================================================
# PART VII: INFORMED (HEURISTIC) SEARCH ALGORITHMS (A*)
# =====================================================================

def heuristic_misplaced_tiles(state):
    """
    Heuristic 1: Misplaced Tiles.
    Counts the number of tiles that are not in their correct goal positions.
    """
    # Dynamically generate the goal state (e.g., [1, 2, 3, 4, 5, 6, 7, 8, 0])
    goal_state = list(range(1, len(state))) + [0] 
    misplaced_count = 0

    # Compare current state and goal state simultaneously using zip()
    for current_tile, goal_tile in zip(state, goal_state):
        # We do not count the blank tile (0) as a misplaced tile
        if current_tile != 0 and current_tile != goal_tile:
            misplaced_count += 1
            
    return misplaced_count

def heuristic_manhattan_distance(state):
    """
    Heuristic 2: Manhattan Distance.
    Calculates the sum of the horizontal and vertical distances of tiles from their goal positions.
    """
    goal_state = list(range(1, len(state))) + [0]
    L = int(len(state) ** 0.5) # Calculate grid dimension dynamically
    total_distance = 0
    
    for current_idx in range(len(state)): 
        tile = state[current_idx]
        
        # Skip the blank space; we only calculate distance for actual numbers
        if tile != 0: 
            # Find where this tile SHOULD be in the goal state
            goal_idx = goal_state.index(tile) 
            
            # Map 1D index to 2D coordinates (row, column) for the current state
            current_row = current_idx // L
            current_col = current_idx % L
            
            # Map 1D index to 2D coordinates (row, column) for the goal state
            goal_row = goal_idx // L
            goal_col = goal_idx % L
            
            # Calculate the absolute difference in rows and columns
            distance = abs(current_row - goal_row) + abs(current_col - goal_col)
            total_distance += distance
            
    return total_distance

def a_star_search(start_state, goal_state, heuristic_func):
    """
    A* Search Algorithm.
    Uses the evaluation function f(n) = g(n) + h(n) to find the most optimal path efficiently.
    - g(n) is the cost so far (moves made)
    - h(n) is the estimated cost to goal (heuristic value)
    """
    start_time = time.time()
    nodes_expanded = 0
    explored_set = set()
    
    # Calculate the initial heuristic (h) cost for the starting state
    # Since we made 0 moves, g = 0, so f(n) = h(n)
    initial_h_cost = heuristic_func(start_state)
    
    # Priority Queue using heapq. 
    # Structure: (f_cost, g_cost/moves, state)
    # heapq automatically sorts elements based on the first item (f_cost)
    frontier = [(initial_h_cost, 0, start_state)] 

    while frontier:
        # Pop the state with the LOWEST f_cost (highest priority)
        f_cost, g_cost, current_state = heapq.heappop(frontier)
        nodes_expanded += 1

        # Check for goal state
        if current_state == goal_state:
            end_time = time.time()
            return f"Goal Reached! Nodes expanded: {nodes_expanded}, Time: {end_time - start_time:.4f} sec, Moves: {g_cost}"

        state_tuple = tuple(current_state)
        
        if state_tuple not in explored_set:
            explored_set.add(state_tuple)
            next_states = successors(current_state)

            for next_state in next_states:
                # Calculate g(n): The exact cost to reach the next state (current moves + 1)
                new_g_cost = g_cost + 1
                
                # Calculate h(n): The estimated cost from next state to goal
                h_cost = heuristic_func(next_state)
                
                # Calculate f(n) = g(n) + h(n)
                total_f_cost = new_g_cost + h_cost 
                
                # Push the new state into the priority queue with its calculated f_cost
                heapq.heappush(frontier, (total_f_cost, new_g_cost, next_state))
                
    return "No solution found."


# =====================================================================
# EXECUTION & TESTING BLOCK (Main Entry Point)
# =====================================================================

if __name__ == "__main__":
    print("-" * 50)
    print("3x3 (8-PUZZLE) TESTS")
    print("-" * 50)
    
    # An initial state known to be solvable
    start_3x3 = [1, 0, 3, 4, 2, 6, 7, 5, 8] 
    
    # Dynamically generate the 3x3 goal state: [1, 2, 3, 4, 5, 6, 7, 8, 0]
    goal_3x3 = list(range(1, len(start_3x3))) + [0]
    
    print("\nRunning Breadth-First Search (BFS)...")
    print(bfs(start_3x3, goal_3x3))
    
    print("\nRunning Iterative Deepening Search (IDS)...")
    print(iterative_deepening_search(start_3x3, goal_3x3))
    
    print("\nRunning A* Search (Heuristic: Misplaced Tiles)...")
    print(a_star_search(start_3x3, goal_3x3, heuristic_misplaced_tiles))
    
    print("\nRunning A* Search (Heuristic: Manhattan Distance)...")
    print(a_star_search(start_3x3, goal_3x3, heuristic_manhattan_distance))

    
    print("\n" + "-" * 50)
    print("4x4 (15-PUZZLE) DYNAMIC SCALABILITY TEST")
    print("-" * 50)
    
    # A slightly scrambled 4x4 initial state
    start_4x4 = [1, 2, 3, 4, 
                 5, 6, 7, 8, 
                 9, 10, 11, 12, 
                 13, 14, 0, 15]
    
    # Dynamically generate the 4x4 goal state
    goal_4x4 = list(range(1, len(start_4x4))) + [0]
    
    print("\nRunning A* Search (Heuristic: Manhattan) on a 4x4 grid...")
    print(a_star_search(start_4x4, goal_4x4, heuristic_manhattan_distance))
    print("-" * 50)