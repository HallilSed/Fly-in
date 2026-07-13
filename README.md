*This project has been created as part of the 42 curriculum by sehallil.*

# Fly-In

An optimized Python drone pathfinding engine and simulation system designed to route multiple autonomous drones through complex spatial graphs under capacity and zone restrictions.

---

## Description

**Fly-In** is a graph traversal and multi-agent movement simulation framework built to solve dynamic network flow and bottleneck routing problems. The goal of the project is to safely dispatch a group of drones from a specified starting hub (`start_hub`) to a destination hub (`end_hub`) in the minimum possible number of turns.

The simulation enforces real-time spatial constraints:
* **Node & Link Capacities:** Each zone (`max_drones`) and connection (`max_link_capacity`) limits how many drones can occupy or traverse it simultaneously.
* **Zone Behavior Types:** Zones can be `normal`, `priority`, `restricted` (requiring additional transit turns), or `blocked` (impassable).
* **Parallel Execution:** Drones must dynamically distribute across alternate parallel routes to prevent severe bottlenecks and reduce overall total turn latency.

---

## Instructions

### Prerequisites
* **Python 3.10+**
* [uv](https://github.com/astral-sh/uv) or `pip` for dependency management

### Installation

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd fly-in
2. Usage:
   ```bash

   make run # default map
   make run ARGS=maps/easy/01_linear_path.txt  # choose the path of the provided maps
3. Example output:
   ```bash
   Rendered simulation:

   Simulation:
   Turn 01: D1-waypoint1
   Turn 02: D1-waypoint2 | D2-waypoint1
   Turn 03: D1-goal | D2-waypoint2
   Turn 04: D2-goal

   Rendered summary:

   Total turns: 4

## Algorithm explanation

## Algorithmic Strategy & Data Structures

### 1. Core Pathfinding Engine: Penalized Iterative Dijkstra

To solve the multi-agent drone routing problem, the system uses a modified version of **Dijkstra’s Shortest Path Algorithm**. 

Standard pathfinding algorithms (like basic BFS or unweighted Dijkstra) only find the single shortest path in total steps. If all drones take the exact same "shortest" route, they accumulate in single-file bottlenecks at tight hubs (e.g., zones with `max_drones=1`).

To achieve **parallel drone dispatch**, our pathfinder uses an **Iterative Penalized Routing strategy**:

1. **Base Path Discovery:** We run Dijkstra to find the initial shortest path from `start_hub` to `end_hub`.
2. **Dynamic Cost Penalties:** After a path is selected, we apply synthetic cost penalties to all visited nodes and connections along that path. The node penalty is inversely proportional to its capacity:
   $$\text{Penalty}(Z) = \frac{\text{Base Penalty}}{\text{max\_drones}(Z)}$$
3. **Multi-Path Extraction:** We execute up to 100+ subsequent Dijkstra passes over the modified graph. Because previously selected paths become artificially "expensive," Dijkstra naturally discovers alternative parallel routes, bypass loops, and overflow channels.

---

### 2. Priority Queue Efficiency: Why `heapq`?

Dijkstra’s algorithm continually needs to select the unvisited node with the absolute smallest tentative distance/cost.

#### Why not a standard list?
If we store node costs in a standard Python `list`:
* Finding the node with the minimum cost requires searching the entire list ($\mathcal{O}(N)$ time complexity).
* For a large graph searched repeatedly over 100 passes, this creates severe performance degradation ($\mathcal{O}(N^2)$ per path).

#### The `heapq` Solution (Min-Heap):
Python’s `heapq` module implements a **Binary Min-Heap** data structure over a standard Python list.
* **Insertion (`heappush`):** Adding a new node state takes $\mathcal{O}(\log N)$ time.
* **Extraction (`heappop`):** Removing and returning the node with the absolute smallest cost takes $\mathcal{O}(\log N)$ time.

By keeping candidate states sorted in a binary heap, the graph search scales efficiently to $\mathcal{O}((E + V) \log V)$ per Dijkstra pass, allowing the pathfinder to calculate hundreds of candidate routes in milliseconds.

---

### 3. How `heapq` and Dijkstra Work Together in `pathfinder.py`

In `pathfinder.py`, the `_run_dijkstra` method uses `heapq` to drive the search frontier:

1. **Priority Queue Tuple Structure:**
   Elements are pushed into the heap as tuples: `(current_cost, current_zone)`. Python automatically compares tuples starting from the first element (`current_cost`), ensuring `heappop()` always pops the state with the lowest cost.

2. **Graph Traversal Loop:**
   ```python
   # Initialize heap with start node at 0 cost
   queue = [(0.0, start_zone)]

   while queue:
       # Extract the cheapest node in O(log N) time
       current_cost, current_zone = heapq.heappop(queue)

       if current_zone == end_zone:
           break  # Destination reached!

       # Skip outdated duplicate entries in heap
       if current_cost > distances[current_zone]:
           continue

       for neighbor in graph.get_neighbors(current_zone):
           # Calculate weight = zone movement cost + accumulated penalties
           total_edge_weight = base_move_cost + zone_penalty + conn_penalty
           next_cost = current_cost + total_edge_weight

           if next_cost < distances[neighbor]:
               distances[neighbor] = next_cost
               previous[neighbor] = current_zone
               
               # Push updated path cost into the min-heap
               heapq.heappush(queue, (next_cost, neighbor))

### Visual Representation Features

#### Visual Representation Features:
The project includes an optimized terminal renderer (renderer.py) designed to enhance the debugging and user experience:

Color-Coded Movements: Terminal ANSI escape sequences highlight drone movements based on target zones (e.g., Green for destination hubs, Orange for restricted/transit zones, Cyan for standard hubs).

Transit Indicators: Explicit notation (D1-zoneA-zoneB) clearly indicates when a drone is mid-transit through multi-turn restricted zones.

Summary Metrics: Formatted per-turn move deltas followed by a clean total turn footprint report.

## Resources

- https://medium.com/basecs/finding-the-shortest-path-with-a-little-help-from-dijkstra-613149fbdc8e
- https://fly-in-visualizer-opal.vercel.app/
- https://www.youtube.com/watch?v=rvxt42na8Ss
- https://docs.python.org/3/library/heapq.html
- https://en.wikipedia.org/wiki/Graph_(discrete_mathematics)
- https://en.wikipedia.org/wiki/Multi-agent_pathfinding