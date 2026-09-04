### ¿Qué agentes lograron salir con el oro en tu mapa y cuáles no?
Con el mapa que hice, solo el ultimo agente logro salir con el oro.

El "simple reflex", "model based" y el "goal_based" se quedaban en el inicio dando vueltas.
Y el "utiliy based" avanzaba y se cai en el pozo.

### ¿Por qué el agente de reflejo simple falla (o tiene suerte) en tu diseño?

Porque solo puede decidir en momento, sin saber en donde esta o que casilla visito.
En la casilla [1,1] de la cueva hay un pozo alado. La regla dice que si hay brisa, gire a la derecha. Pero como girar no cambia la casilla se queda en un bucle infinito sobre la misma casilla.
Intente quitando ese pozo y avanzo hasta el siguiente pozo y sucedio lo mismo, se queda alado del pozo dando vueltas.

### ¿Cómo cambia el resultado del agente basado en modelo si acercas o alejas un pit de la casilla inicial?

Para el mapa que diseñe, el "model based" se quedaba en el mismo lugar dando vueltas, probe quitar el pozo de la posicion 1,2 y de esa forma el agente logra moverse y tomar el oro. 

Al acerca el pit al inicio, el agente percibe breeze por lo que no sabe cual de las casillas es segura, entonces se queda en un loop dando vueltas en el inicio. En el caso donde ya no existia el pit eso hace que ambos caminos ya no sean ambiguos por lo que si logra tomar el oro.