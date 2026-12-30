# Scout Ant — Algorithm Specification

## 1. Grid

The algorithm operates on an unbounded two-dimensional orthogonal grid.

Each cell is identified by integer coordinates:

(x, y) ∈ Z²

Each cell contains a state belonging to:

G(x, y) ∈ {0, 1, 2, 3}

The initial state of every cell is:

For all (x, y) ∈ Z², G(x, y) = 0

## 2. Cell States

| State | Colour |
|---:|---|
| 0 | Red |
| 1 | Yellow |
| 2 | Green |
| 3 | Blue |

A cell's state advances cyclically whenever the ant occupies it at the beginning of an iteration.

The transition function is:

T(c) = (c + 1) mod 4

## 3. Ant State

The algorithm contains exactly one ant.

Its state consists of:

- Position P = (x, y), where x, y ∈ Z.
- Direction θ ∈ {0°, 90°, 180°, 270°}, measured in degrees clockwise from Up.

The initial ant state is:

P₀ = (0, 0)

θ₀ = 0°

## 4. Direction and Movement

The movement vector associated with each direction is:

| Direction | θ | D(θ) |
|---|---:|---|
| Up | 0° | (0, -1) |
| Right | 90° | (1, 0) |
| Down | 180° | (0, 1) |
| Left | 270° | (-1, 0) |

Coordinates use the convention that positive x points right and positive y points down.

Movement is defined as:

P' = P + D(θ)

## 5. Direction Transition

The direction change is determined exclusively by the state of the destination cell.

| Destination state | Colour | Rotation |
|---:|---|---:|
| 0 | Red | -90° |
| 1 | Yellow | +90° |
| 2 | Green | 0° |
| 3 | Blue | 180° |

Define the direction transition function:

R(c) =

- -90° if c = 0
- +90° if c = 1
- 0° if c = 2
- 180° if c = 3

The resulting direction is:

θ' = (θ + R(G(P'))) mod 360°

## 6. Iteration

One iteration consists of the following operations, in the specified order:

1. **Shift:** Update the state of the currently occupied cell.
2. **Step:** Move one cell forward using the current direction.
3. **Scout:** Read the state of the destination cell.
4. **Turn:** Update the direction using the direction transition function.

Formally, given the state (G, P, θ) before an iteration:

- G' is the grid G with the state of P advanced by one modulo 4.
- P' = P + D(θ)
- θ' = (θ + R(G'(P'))) mod 360°

The grid state G', position P', and direction θ' become the input state of the next iteration.

The destination cell is inspected after movement. Its state is not modified during the Scout or Turn operations.

## 7. Execution

The algorithm repeats the iteration indefinitely:

(Gₙ₊₁, Pₙ₊₁, θₙ₊₁) = F(Gₙ, Pₙ, θₙ)

where F is the iteration transition defined in Section 6.

No termination condition, grid boundary, additional agent, or external input is defined by the algorithm.