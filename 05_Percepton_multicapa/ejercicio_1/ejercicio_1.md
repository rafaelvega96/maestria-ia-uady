# Ejercicio 1: Perceptron Multicapa

- [04_Multilayer perceptron](https://colab.research.google.com/drive/1g6DfUxKnWVD6Fa7swP0N4iGT5xAw50hA#scrollTo=qKt1Fyn1KAKj)
- [05_Keras - multilayer perceptron](https://colab.research.google.com/drive/1fef0uT-3HyXIxYsmNA6hedaqgDnYLGUD#scrollTo=OlEw68yxOJA0)

¿Bajar más el error al añadir dos capas, o se estancó / empeoró? ¿Igual en NumPy y en Keras?

En ambos casos empeoro el error al aumentar mas capas. El error no aumento igual, pero si en los 2 casos aumentaron.

| Implementación | Original (4×3×3) | Profunda (4×3×3×3×3) | Cambio |
| --- | --- | --- | --- |
| NumPy (a mano) | 0.0562 | 0.3468 | ×6.2 peor |
| Keras | 0.1531 | 0.2222 | ×1.45 peor |

¿Las curvas de la notebook 01 y de Keras se parecen con la misma topología? Si no, ¿qué diferencias de implementación podrían explicarlo (orden de los datos, inicialización, vectorización, etc.)?

No, no se parecen. 

Orden de los datos.

Para el primer notebook, se usa bucle recorre X en el orden original del dataset, que en Iris viene agrupado por clase (primero las 50 de clase 0, luego las 50 de clase 1, luego las 50 de clase 2) — nunca se mezcla. Eso puede sesgar el aprendizaje dentro de cada época hacia la última clase vista.

Para el notebook con keras se utiliza, Model.fit que baraja los datos en cada época. Esa aleatorización adicional ocasiona que las graficas no sean iguales.

Inicialización.

generate_weights usa uniform(-0.5, 0.5) fijo sin importar el tamaño de la capa; Keras usa Glorot uniform por defecto, que escala el rango según el número de entradas/salidas de cada capa. Esto afecta el punto de partida del error y como se comporta el gradiente en redes profundas

Vectorización.
Para el notebook 1 se usan más correcciones. La curva que baja "a los saltos", con más ruido/zigzag, porque cada corrección se basa en una sola muestra y puede sobre-reaccionar a un caso raro.

Para el notebook con keras se usan menos correcciones pero más "informadas". La curva más suave, porque cada ajuste ya promedió el error de 32 ejemplos distintos, cancelando el ruido de casos individuales, pero también avanza menos veces por época.
