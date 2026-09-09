# Ejercicio 1: Búsqueda no informada

## Tabla comparativa de algoritmos

## Resultados de ejecución: Lugoj → Fagaras

| Algoritmo | Detalle | Status | Path | Depth | Cost | Expanded |
|-----------|-------------|---------|------------------------------------------------------------------|:-----:|:--------:|:--------:|
| BFS | — | success | Lugoj → Timisoara → Arad → Sibiu → Fagaras | 4 | 468 km | 7 |
| UCS | — | success | Lugoj → Timisoara → Arad → Sibiu → Fagaras | 4 | 468 km | 11 |
| DFS | — | success | Lugoj → Mehadia → Drobeta → Craiova → Pitesti → Bucharest → Fagaras | 6 | 715 km | 6 |
| DLS | limit=2 | cutoff | — | — | — | 3 |
| DLS | limit=4 | success | Lugoj → Timisoara → Arad → Sibiu → Fagaras | 4 | 468 km | 7 |
| IDS | last_limit=4 | success | Lugoj → Timisoara → Arad → Sibiu → Fagaras | 4 | 468 km | 16 |


- ¿BFS encontró el camino con menos carreteras? ¿UCS el de menos km?

BFS encontró el camino con menos carreteras. BFS busca la solucion con menos aristas. 

En teoria UCS debio encontrar el camino con menos costo, pero revisando el diagrama, encontro el mismo camino haciendo mas pasos. Yo creo que se debe a una coincendecia.

- ¿Por qué DFS puede devolver un camino más largo aunque el grafo sea el mismo?

DFS no evalua cercania, ni el costo al decidir que expadir, solo sigue profundizando por la primera rama disponible hasta encontrar un obstaculo o llegara a la meta.

- ¿Con qué --limit DLS pasó de cutoff a solución, y cómo se relaciona eso con la profundidad del camino de BFS/IDS?

Con limit=4, El limite que soluciona es igual a la profundida de la solucion optima en numero de pasos, con limit=4, el limite se iguala la profundida real de la solucion, para que DLS llegue a Fagaras.