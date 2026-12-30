
# Scout Ant — Algorithm Specification

## 1. Grid

The algorithm operates on an unbounded two-dimensional orthogonal grid.

Each cell is identified by integer coordinates:

\[
(x,y)\in\mathbb{Z}^2
\]

Each cell contains a state \(G(x,y)\) belonging to:

\[
G(x,y)\in\{0,1,2,3\}
\]

The initial state of every cell is:

\[
\forall(x,y)\in\mathbb{Z}^2,\quad G(x,y)=0
\]

## 2. Cell States

| State | Colour |
|---:|---|
| 0 | Red |
| 1 | Yellow |
| 2 | Green |
| 3 | Blue |

A cell's state advances cyclically whenever the ant occupies it at the beginning of an iteration.

The transition function is:

\[
T(c)=(c+1)\bmod 4
\]

## 3. Ant State

The algorithm contains exactly one ant.

Its state consists of:

- Position \(P=(x,y)\), where \(x,y\in\mathbb{Z}\).
- Direction \(\theta\in\{0,90,180,270\}\), measured in degrees clockwise from Up.

The initial ant state is:

\[
P_0=(0,0)
\]

\[
\theta_0=0^\circ
\]

## 4. Direction and Movement

The movement vector associated with each direction is:

| Direction | \(\theta\) | \(D(\theta)\) |
|---|---:|---|
| Up | \(0^\circ\) | \((0,-1)\) |
| Right | \(90^\circ\) | \((1,0)\) |
| Down | \(180^\circ\) | \((0,1)\) |
| Left | \(270^\circ\) | \((-1,0)\) |

Coordinates use the convention that positive \(x\) points right and positive \(y\) points down.

Movement is defined as:

\[
P'=P+D(\theta)
\]

## 5. Direction Transition

The direction change is determined exclusively by the state of the destination cell.

| Destination state | Colour | Rotation |
|---:|---|---:|
| 0 | Red | \(-90^\circ\) |
| 1 | Yellow | \(+90^\circ\) |
| 2 | Green | \(0^\circ\) |
| 3 | Blue | \(180^\circ\) |

Define the direction transition function:

\[
R(c)=
\begin{cases}
-90^\circ & c=0\\
+90^\circ & c=1\\
0^\circ & c=2\\
180^\circ & c=3
\end{cases}
\]

The resulting direction is:

\[
\theta'=(\theta+R(G(P')))\bmod 360^\circ
\]

## 6. Iteration

One iteration consists of the following operations, in the specified order:

1. **Shift:** Update the state of the currently occupied cell.
2. **Step:** Move one cell forward using the current direction.
3. **Scout:** Read the state of the destination cell.
4. **Turn:** Update the direction using the direction transition function.

Formally, given the state \((G,P,\theta)\) before an iteration:

\[
\begin{aligned}
G' &= G\text{ with }G'(P)=(G(P)+1)\bmod 4\\
P' &= P+D(\theta)\\
\theta' &= (\theta+R(G'(P')))\bmod 360^\circ
\end{aligned}
\]

The grid state \(G'\), position \(P'\), and direction \(\theta'\) become the input state of the next iteration.

The destination cell is inspected after movement. Its state is not modified during the Scout or Turn operations.

## 7. Execution

The algorithm repeats the iteration indefinitely:

\[
(G_{n+1},P_{n+1},\theta_{n+1})
=
F(G_n,P_n,\theta_n)
\]

where \(F\) is the iteration transition defined in Section 6.

No termination condition, grid boundary, additional agent, or external input is defined by the algorithm.
