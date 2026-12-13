# Demà, millor · Diario 0–10

Aplicación local de la hackathon. Incluye la interfaz del equipo, el modelo entrenado, sus 100.000 ejemplos sintéticos, la base de datos de la app y las pruebas. **Usad solo datos ficticios.** Las estimaciones sirven para enseñar el funcionamiento del diario. Carecen de validación clínica y no permiten detectar brotes ni pseudobrotes.

## Actualización desde la primera versión

Si tienes abierta la versión anterior, ciérrala con **Ctrl+C** antes de iniciar la nueva. En este ordenador puedes usar la misma carpeta. Si utilizas el ZIP en otro ordenador, el programa comienza sin cuentas ni registros de otros usuarios.

La actualización conserva `privat/dema.sqlite3` como copia de origen. Cuando se abre por primera vez la base de las cuentas, se importan los datos en `privat/dema_v2.sqlite3` si la primera versión se encuentra en esa misma carpeta. La importación se realiza una sola vez. La demo sigue aislada. Para actualizar desde un ZIP sin perder tus registros, extrae el contenido en una carpeta nueva y coloca una copia de tu carpeta `privat` en ella **antes** de crear una cuenta o iniciar sesión. Mantén esa copia en tu equipo.

Los valores anteriores se multiplican por 2,5 para comparar ambas escalas. Un 3 de 4 pasa a 7,5 de 10. Se mantiene la previsión emitida en su día. Si editas el registro de hoy y tiene valores fraccionarios, elige el entero que mejor los represente. Los cambios se guardan al pulsar el botón del diario. El ajuste individual del modelo nuevo se reconstruye usando los pares históricos disponibles al guardar el siguiente registro. El historial y el CSV distinguen los datos antiguos.

## Abrir en Windows

1. Si recibes el ZIP, haz clic derecho y elige **Extraer todo**. Entra en la carpeta **DemaMillor**.
2. Haz doble clic en **INICIAR.cmd**. Mantén abierta la ventana de la consola. Si el navegador no se abre solo, copia la dirección que aparece en ella. Suele ser http://127.0.0.1:8527.
3. Pulsa **Explora la demo** para empezar al instante. Si prefieres crear una cuenta local, elige el idioma y pulsa **Continua**.
4. Para cerrar el servidor, pulsa **Ctrl+C** en la consola.

El lanzador busca Python 3.11 o posterior. Si faltan paquetes los instala en un entorno dentro de la carpeta. En ese caso la primera ejecución requiere conexión. El modelo ya está entrenado. El archivo principal es `app.py` y el comando desde una terminal de la carpeta es `python iniciar.py`. En macOS o Linux usa `python3 iniciar.py`. Para ejecutar directamente con Streamlit, usa `python -m streamlit run app.py` y abre la dirección que indique.

## Demo para el jurado en un minuto

1. **Explora la demo** abre **Dades** con 21 días simulados en una cuenta temporal. Cambia entre 7 días, 30 días y todo el historial. El gráfico verde muestra lo registrado y el naranja, lo que se había previsto el día anterior. Prueba las dos medidas.
2. Pulsa **Fes el registre d’avui**. Elige por ejemplo 6–7 horas, calidad 7, fatiga 6, estrés 8, actividad 3 y dolor de intensidad 5. Guarda.
3. En **Predicció** aparece la previsión de mañana, junto con la comparación de hoy. Abre **Com s’adapta a tu?** para mostrar el valor base, el personalizado y cuántas comparaciones se han hecho. **Prova altres valors** permite explorar un escenario sin guardarlo.
4. En la fecha real puedes pulsar **Utilitza Open-Meteo per a Barcelona**. El historial de ejemplo y los días adelantados tienen meteorología ficticia claramente marcada.
5. Pulsa **Simula el dia següent**, introduce una fatiga diferente, guarda y entra en **Dades**. En **Dia a dia** elige la fecha que quieras. Puedes descargar el historial en CSV.
6. Cierra sesión desde el icono de perfil. El historial de la demo desaparece. El botón para simular el paso del tiempo solo está disponible en la demo.

## Qué se guarda cada día

El formulario del equipo mantiene horas y calidad del sueño, fatiga, estrés, actividad, síntomas con sus intensidades y notas opcionales. Arrastra o toca la barra para elegir un entero de 0 a 10. La posición «—» deja la pregunta sin contestar. También puedes usar las flechas del teclado. Las primeras cinco respuestas son obligatorias. El cero es una respuesta válida y las casillas empiezan vacías. La hora de sueño se mantiene por tramos y la escala EDSS del perfil conserva sus medios puntos. Si se marca fatiga en la lista de síntomas se reutiliza el valor indicado en la tercera pregunta. Las previsiones pueden incluir decimales porque son estimaciones. La fecha es la de **Europe/Madrid**.

| Momento | Acción | Qué se conserva |
| --- | --- | --- |
| Lunes | Guardas el registro | Se emite una previsión fechada para el martes. |
| Martes | Anotas cómo te encuentras | Se compara con la previsión del lunes y se ajusta el modelo personal antes de estimar el miércoles. |
| Martes | Corriges el registro | Se rehace el ajuste desde el estado del lunes y se sustituye la estimación del miércoles. La del martes permanece intacta. |
| Miércoles | No haces registro | Su previsión queda sin comparar. No se asigna a otro día. |

La diferencia es el valor registrado menos el previsto. Un resultado positivo indica que el valor registrado fue mayor. El error medio absoluto es la media de esas distancias sin signo, en puntos sobre cuatro y solo en fechas con ambos valores. El gráfico excluye el futuro. La previsión pendiente para mañana se consulta en el selector de fechas.

En **Dades**, la intensidad es la mayor gravedad seleccionada entre los síntomas de ese día. Marcar «ningún síntoma» equivale a cero. Dejar la pregunta sin contestar evita que esa medida se use como resultado para aprender o calcular errores. Para la entrada del modelo se usa en ese caso el promedio reciente disponible o el punto medio.

## Datos y aprendizaje

- `dades/diari_sintetic.csv` contiene 1.000 perfiles simulados con 100 pares día–día siguiente cada uno. Hay 200 perfiles por respuesta del alta, con 20.000 ejemplos por opción. Esta distribución es de prueba y no representa prevalencias reales. En los datos sintéticos todas las preguntas tienen respuesta y un cero en `sev_*` indica ausencia. En la exportación del historial de una cuenta, una severidad vacía significa que no se marcó ese síntoma. La columna `peak` queda vacía si se omitió la pregunta, y vale cero si se indicó expresamente que no había síntomas.
- **X** usa el tramo de sueño, calidad, fatiga, estrés, actividad, intensidad máxima, número de síntomas, medias de fatiga e intensidad de los últimos siete días naturales, impacto declarado, máxima prevista, cambio de máxima y humedad prevista. El tipo de EM selecciona un ajuste del modelo. Las notas, el correo, la puntuación EDSS y la actividad de la enfermedad quedan fuera del cálculo.
- **Y** tiene dos columnas, `next_fatigue` y `next_peak`. Ambas se obtienen del día siguiente de la misma persona. La etiqueta de un día futuro nunca se usa para emitir su propia previsión.
- **Modelo base**. Dos bosques de 32 árboles aprenden de los datos simulados. Una regresión regularizada recoge variaciones continuas y añade un ajuste para RRMS, SPMS o PPMS. «No lo sé» y «Prefiero no responder» se guardan por separado y utilizan el modelo general. Las diferencias entre grupos son hipótesis ficticias para probar el código. No implican que un tipo de EM sea más grave que otro.
- **Ajuste recursivo**. Cada cuenta tiene dos regresiones personales por mínimos cuadrados recursivos. Aprenden de la diferencia entre la observación y la base guardada, según la fatiga, el estrés y el contexto térmico disponibles cuando se emitió la previsión. Se limita la corrección a ±2 puntos y el resultado a [0, 10]. Solo cambia la cuenta que aporta la respuesta. El modelo global permanece fijo y no aprende de sus propias predicciones.
- **Simulaciones**. Las sustituciones de un solo factor ayudan a explicar cómo se mueve el cálculo. No demuestran causalidad.

### Elección de la escala

El generador produce directamente once niveles distintos para cada puntuación. En 10.000 días de validación se compararon dos modelos base entrenados sobre las mismas 800 personas ficticias. En uno se redondearon las respuestas de entrada a cinco niveles y se volvieron a calcular las medias de siete días. En el otro se mantuvieron los once niveles. Se conservaron los mismos objetivos de 0 a 10 y los mismos datos meteorológicos para ambos.

| Error medio absoluto sobre 10 en validación | Fatiga | Intensidad máxima |
| --- | ---: | ---: |
| 5 niveles de entrada | 1,4499 | 1,4060 |
| 11 niveles de entrada | 1,4259 | 1,3856 |

La ventaja es pequeña. La elección permite anotar cambios de un punto con el mismo número de preguntas. El experimento cuantifica la diferencia en una simulación. No evalúa la facilidad de uso ni la fiabilidad de las respuestas de pacientes.

### Resultados de prueba

Los conjuntos de entrenamiento, validación y prueba tienen 800, 100 y 100 perfiles distintos, respectivamente. El ajuste personal se evalúa en orden cronológico. En cada paso primero se predice y después se revela la respuesta del día siguiente.

| Error medio absoluto sobre 10 en la prueba sintética | Fatiga | Intensidad máxima |
| --- | ---: | ---: |
| Repetir el valor de hoy | 1,5760 | 1,5947 |
| Modelo base | 1,4093 | 1,4122 |
| Con ajuste individual | 1,3919 | 1,3951 |

La mejora en esta simulación es pequeña. Estas cifras no miden precisión en pacientes. El informe reproducible está en `dades/resultats.json`.

## Tiempo y almacenamiento

En el alta puedes elegir el municipio. El valor inicial es Barcelona. Desde el icono de perfil se pueden buscar más localidades y cambiar el idioma. El calendario usa la hora de Madrid también para otras ciudades. Al guardar, la cuenta normal solicita a [Open-Meteo](https://open-meteo.com/en/docs) la máxima de hoy y la de mañana, la mínima de mañana, la humedad horaria y la probabilidad máxima de precipitación. El cambio es máxima de mañana menos máxima de hoy. La mínima y la lluvia son informativas. La búsqueda usa [Open-Meteo Geocoding](https://open-meteo.com/en/docs/geocoding-api).

Al servicio meteorológico solo se envían el nombre buscado o las coordenadas del municipio y los parámetros de consulta. Se conserva la previsión que se usó en cada cálculo. La caché se renueva en intervalos de 30 minutos. Si falla la red, se reutiliza el pronóstico ya guardado para el mismo día y municipio si existe. De lo contrario se indica la falta de conexión y se usan internamente 20 °C, variación cero y humedad del 55 %. Puedes reintentar desde Predicció. Los valores de referencia nunca aparecen como datos meteorológicos reales.

Las cuentas se crean en `privat/dema_v2.sqlite3` a partir de `dades/esquema.sql`. La base nueva empieza vacía. La demo utiliza SQLite en memoria. Las cuentas, el perfil, los registros, el estado personal, las previsiones y los gastos se separan por usuario. El prototipo no importa archivos JSON de versiones anteriores. Las contraseñas se guardan con sal y PBKDF2. El historial local y las exportaciones carecen de cifrado propio. Evita compartir `privat`, las exportaciones personales o contraseñas reales. El servidor escucha en el ordenador local.

## Código y comprobaciones

| Archivo | Función |
| --- | --- |
| `app.py`, `registre.py` | Navegación, idiomas, perfil, alta y diario |
| `prediccio.py`, `dades.py` | Pronósticos, histórico, gráficos y descarga |
| `meteo.py`, `diari.py`, `migracio.py` | Tiempo, SQLite e importación local |
| `escala.py`, `comparar.py` | Valores permitidos y prueba de cinco frente a once niveles |
| `generar.py`, `entrenar.py`, `bosque.py`, `model.py` | Simulación, entrenamiento e inferencia |
| `dades/model.json` | Modelo entrenado listo para cargar |
| `despeses.py`, `pantalla_despeses.py` | Cálculos y pantalla de gastos del equipo |
| `demo.py`, `test_app.py` | Cuenta de muestra y pruebas de integración |

Dentro de la carpeta, ejecuta `python iniciar.py --comprobar` para probar el servidor y las pantallas con cuentas temporales. En Windows también puedes usar `INICIAR.cmd --comprobar`. Los mensajes de Streamlit sobre el contexto de prueba pueden aparecer al ejecutar las pruebas desde la consola.

Para regenerar el CSV sintético usa `python generar.py`. Para volver a entrenar sobre ese CSV usa `python entrenar.py` y reinicia la aplicación. Estos dos comandos reemplazan los archivos de simulación y el modelo, sin acceder a las cuentas. Si cambias la definición del modelo, incrementa `VERSION` en `model.py` antes de entrenar para reiniciar las correcciones incompatibles. La semilla y las fórmulas artificiales están en `generar.py`.

Para repetir la comparación entre escalas ejecuta `python comparar.py` después del entrenamiento. El informe queda en `dades/comparacio.json`.

Probado con Python 3.14.7, Streamlit 1.68.0, NumPy 2.5.5, pandas 3.1.2 y requests 2.34.2.
