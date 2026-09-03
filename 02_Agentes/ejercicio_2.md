### 1. Asistente virtual de voz

- **Performance:** Interpretar correctamente la intencion de un usuario, de forma util y rapida. Minimizar malentendidos y solicitudes repetidas
- **Environment:** Espacio donde el usuario se encuentra (sala, hogar, oficina, auto) con ruido variable de fondo, distintos acentos e idiomas, posibles multiples hablantes, dependencia de conexion a internet.
  - Parcialmente observable. El agente solo percibe lo que capta el microfono. No conoce nada del estado completo del usuario.
  - Estocastico. Una misma entrada de voz puede generar distintos resultados
  - Secuencial. Lo que dice el usuario afecta lo que responda el agente despuess
  - Dinamico. El entorno puede cambiar mientras el agente procesa la entrada.
  - Continuo. La señal de audio es continua en el tiempo
  
- **Actuators:** bocina, pantalla, control de otros dispositivos, envio de comandos a apps de musica, mensajeria, recordatorios.
- **Sensors:** microfono para capturar la voz, historial de conversion, contexto del usuario, señal de red.

### 2. Robot aspirador doméstico 

- **Performance:** Mantener un area superficial limpia de suciedad haciendo un minimo trayecto y consumiendo poca energia en consecuencia.
- **Environment:** interior de una vivienda acotada por la mismas paredes, presencia de personas y mascotas
  - Parcialmente observable. La aspiradora tiene limitada la vision de su entorno, solo conoce hasta donde alcancen sus sensores.
  - Estocastico. Puede que el robot, resbale, choque etc. El resultado puede ser diferente al esperado.
  - Dinamico. El entorno cambia mientras el robot actua.Las personas, mascotas se mueven y los muebles igual.
  - Continuo. El area donde se movera el robot es continuo. Asi como la velocidad y la direccion.
- **Actuators:** Motor para direccion, Motor para ruedas, encender y apagar el aspirado.
- **Sensors:** Sensor de presencia y proximidad, Sensor de particulas?(Tengo una aspiradora Dyson y veo que puede calcular que particulas y tamaño se van aspirando, entonces supongo que algo asi existe). camara para mapear el lugar.

### 3. Sistema de recomendación de streaming 

- **Performance:** Dar recomendaciones con relevacion y satisfacción para el usuario.
- **Environment:** plataforma digital con un catalogo de contenido, comportamiento del usuario, gustos que cambian con el tiempo, contexto externo de las tendencias y/o lanzamientos nuevos.
  - Parcialmente observable. El agente solo ve el comportamiento registrado del usuario, no el estado de animo real o contexto de su vida.
  - Estocastico. No hay forma de saber si al usuario le gustara lo recomendado
  - Secuencial. El historial de contenido influye en las recomendaciones futuras.
  - Dinamico. El catalogo cambia, las preferencias del usuario tambien con el tiempo.
  - Discreto. El catalogo de contenido es finito.
- **Actuators:** enviar notificaciones push o correos con sugerencias, destacar en el catalogo principal.
- **Sensors:** historial de reproducción, calificaciones o "me gusta", busquedas del usuario.

### 4. Vehículo autónomo en ciudad

- **Performance:** Llegar al destino de forma segura y respetando las leyes de trafico, minimizando el tiempo de trayecto y consumo de combustible.
- **Environment:** Ciudad, calles, vias con trafico, peatones, ciclistas, condiciones climaticas como lluvia.
  - Parcialmente observable. Lo sensores no cubren todo el entorno.
  - Estocastico. El resultado de las acciones puede variar por el camino, compotamientos de otros vehiculos o alguna falla en los sensores.
  - Secuencial. Cada decision de manejo depende del contexto de las anteriores.
  - Dinamico. El entorno va cambiando mientras el vehiculo decide, los autos se mueven, los peatones se mueven y los semaforos cambian.
  - Continuo. La posicion, velocidad y tiempo, son variables continuas.
- **Actuators:** volante, frenos, acelerador, señales direccionales, bocina y voz para comunicar al pasajero.
- **Sensors:** camaras, gps, sensores de proximidad, giroscopio, microfono, conexion a mapas y datos de trafico en tiempo real.

### 5. Agente de trading algorítmico en bolsa 

- **Performance:** Maximizar las ganancias y minimizar las perdidas al comprar y vender acciones en la bolsa
- **Environment:** mercado financiero, noticias y eventos que afecten los precios
  - Parcialmente observable. El agente puede ver precios, datos publicos del mercado, pero no conoce todo el mercado y los movimientos que pudieran ocurrir.
  - Estocastico. El mercado de bolsa es dinamico por lo que un mismo movimiento de compra/venta puede tener distintos resultados
  - Secuencial. Las decisiones de trading pasadas afectan las ordenes de compra/venta siguientes.
  - Dinamico. El mercado de bolsa se mueve de manera continua y dinamica.
  - Continuo. Los precios son variables continuas.
- **Actuators:**  comprar o vender acciones, enviar alertas al usuario humano
- **Sensors:** API para crear ordenes de compra/venta, API para obtener precios de mercado en tiempo real, indicadores tecnicos, estado de la cuenta.

### 6. Sistema de diagnóstico médico asistido por IA

- **Performance:** Minimizar los falsos positivos y falsos negativos al dar un diagnostico medico.
- **Environment:** Hospital, consultorio, distintas condiciones.
  - Parcialmente observable. Solo puede ver datos que se le proporcionan, no el estado real del paciente.
  - Estocastico. Hay sintomas que se presentan en multiples enfermedades.
  - Episodico. Cada paciente es independiente, el diagnostico de un paciente no depende, ni afecta a otro paciente.
  - Estatico. Los datos durante el diagnostico no cambian durante el proceso.
  - Discreto. Los diagnosticos para un paciente son finitos.
- **Actuators:** generar un diagnostico medico, indicar hallazgos en estudios, emitir alertas de urgencia al personal medico, recomendar estudios adicionales.
- **Sensors:** historial clinico del paciente, resultados de laboratorio, signos vitales y síntomas reportados 

### 7. Dron de inspección de infraestructura 

- **Performance:** Detectar daños o anomalias en la infraestructura inspeccionada, minimizando el tiempo de vuele y el cosnumo de bateria, evita colisiones.
- **Environment:** espacio donde se movera alrededor de la infraestructura, condiciones climaticas como viento y lluvia, osbtaculos fijos y moviles.
  - Parcialmente observable. Las camaras y sensores solo cubren un parte de la vision del dron.
  - Estocastico. El viento, condiciones climaticas pueden generar resultados distintos. 
  - Secuencial. La ruta de inspección se planea segun un recorrido inicial.
  - Dinamico. Las condiciones climaticas, el entorno puede cambiar mientras el dron vuela.
  - Continuo. La posicion, altura, velocidad y orientacion son variables continuas.
- **Actuators:** motores de las helices, luces para iluminación, marcado de puntos de interes, envio de reportes.
- **Sensors:** camaras, GPS, sensores de proximidad, acelerometro, sensor de nivel de bateria.

### 8. Agente jugador de ajedrez

- **Performance:** Ganar o al menos empatar la partida evaluando las jugadas dentro del tiempo disponible.
- **Environment:** tablero de ajedrez, un oponente
    - Observable. El tablero es completamente visible, no hay información oculta.
  - Deterministico. El resultado es el esperado la mover una pieza.
  - Secuencial. Cada jugada depende del estado del tablero y de las jugadas anteriores.
  - Estatico. El tablero no cambia mientras el agente esta pensando su proxima jugada.
  - Discreto. Las piezas, posiciones y movimientos son finitos.
- **Actuators:** Depende si es digital o fisico, mover una pieza, captura una pieza, promover un peon, declarar un jaque, ofrecer o aceptar tablas, presionar el reloj de tiempo.
- **Sensors:** camara para ver el tablero, un brazo robotico en caso de que sea un agente fisico.