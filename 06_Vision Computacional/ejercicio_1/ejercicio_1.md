# Ejercicio 1: Vision Computacional

Colab: https://colab.research.google.com/drive/1jw46OmBEjGnauuy-AMOVAw5ZtwNFU1OC?usp=sharing

- ¿Qué clases detectó YOLO en las fotos de Ultralytics y cuáles en la tuya?
  En la Zindae detecto personas y corbatas
  Y en la bus detecto personas, un autobus y una señal del alto

  Yo le pase una foto de mis mascotas acostadas en el suelo y con la primera detecto que eran perros. 
  Pero con la segunda detecto que eran gatos. Probe con otra foto y detecto un sofa.

- ¿Algún objeto evidente de tu foto no salió etiquetado? ¿Por qué podría pasar (clase que no está en COCO, objeto chico, recorte, umbral de confianza)?
  Confunde los perros con gatos. Leyendo mas sobre la libreria no es un tema de confucion, esto podria deberse a la forma en que se ven en la foto, acostados o enroscados y eso haga que las visuales claves no se distigan para perro o gato.
  Otra cosa es que la confianza entre clases sea muy cercana.
  
  Hice una segundo intento con otra foto en donde habian 2 perros, un gato, una guitarra y un puff. 

  No detecto la guitarra, leyendo documentación de la libreria, Guitar no es una clase de COCO, por lo que no es que umbral de confianza sea bajo, no fue entrenado para reconocer guitarras 
  

- ¿La predicción de la celda CLI y la de model(...) coinciden sobre tu misma imagen?
  No, en la primera detecto perros y en la segunda detecto gatos. 

  Hice una segunda prueba con otra foto en donde habian gatos perros y mas objetos. 
  En la primera solo detecto un perro y lo etiqueto como gato. 
  En la segunda detecto a los perros como gatos pero no al gato y detecto un sofa.