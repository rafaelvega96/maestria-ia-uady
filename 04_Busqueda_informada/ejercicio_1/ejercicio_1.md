# Ejercicio 1: Búsqueda informada

## Resultados de ejecución: Lugoj → Fagaras

| Algoritmo | Heurística | Path | Depth | Cost | Expanded |
|-------------------------|--------------------------------------|----------------------------------------------------------------------|:-----:|:------:|:--------:|
| Greedy best-first search | Distancia euclidiana a Fagaras | Lugoj → Mehadia → Drobeta → Craiova → Rimnicu Vilcea → Sibiu → Fagaras | 6 | 590 km | 7 |
| A* search | Distancia euclidiana a Fagaras | Lugoj → Timisoara → Arad → Sibiu → Fagaras | 4 | 468 km | 7 |

- ¿A* encontró el camino de menos km? ¿Greedy coincidió o se desvió?
  Si, A* encontro el camino con menos km.
  Y Greede se desvio.
  A* combino costo real + estimación y por eso es óptimo. Greedy solo persiguio la estimación y por eso se desvia.

- ¿Por qué Greedy puede devolver un camino más caro aunque h sea admisible?
  Greedy prefirio Mehadia(h=176) sobre Timisora (h=215) por la cercania heuristica a la meta, no nota que esa rama costaria 590km a los 468km que usa A*.

- En el camino de A*, ¿f tiende a no disminuir a lo largo de la ruta? Relaciónalo con que h sea consistente (en particular si el destino es Bucharest y se usa la tabla AIMA
    f nunca puede disminuir al pasar de un node a su sucesor en el arbol de busqueda de A*. A* con una h consistente no necesita reabrir nodos, a diferencia de cuando solo se exige admisibilidad.