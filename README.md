1 Acerca del proyecto: Se implementa un flujo completo de datos desde una API pública hasta dashboards listos para consumo, asegurando eficiencia técnica y valor de negocio.
Primero, los datos se ingieren de forma incremental, procesando solo los últimos 45/60 días asi el pipeline implementa carga incremental basada en la ventana móvil, minimizando reprocesamiento y mejorando eficiencia operacional.

Luego, los datos se limpian y estructuran en un modelo analítico central. A partir de ahí se generan datasets agregados optimizados para BI, lo que garantiza consultas rápidas y métricas consistentes.
Se calculan indicadores clave:
financiera, operativa y territorial. Esto permite monitorear ingresos, eficiencia, comportamiento de demanda y detectar anomalías.
Finalmente, los resultados se publican en dashboards públicos, asegurando acceso ágil a información confiable.
El diseño no solo demuestra capacidad técnica de implementación, sino también criterio de negocio y preparación para operación en producción mediante monitoreo, control de calidad y estrategia incremental.

/**********************************************************************************************/
2 Acerca del alcance recomendado: Se realizan pruebas satisfactorias con ambos rangos requeridos, se recomienda una ventana de 60 días porque mejora la capacidad analítica sin impacto significativo en performance, considerando que el proceso es incremental y los datasets para BI están agregados.

/**********************************************************************************************/
3 Acerca del modelo utilizado: Se usa un enfoque del tipo "modelo analítico desnormalizado con tabla de hechos central y data marts agregados" con una tb de hechos "fact_trips" y tres con datos agregados para BI "dm_daily_kpis", "dm_hourly_kpis", "dm_zone_kpis". La granularidad de la tb de hechos es un registro por viaje indivudual (cada fila representa un viaje). La granularidad de la tb "dm_daily_kpis" es de una fila por dia (cada fila representa un dia) . La granularidad de la tb "dm_hourly_kpis" es la de un fila por combinacion entre day_of_week, trip_hour. La granularidad de la tb "dm_zone_kpis" es la de un fila por community_area.

Llaves y claves: todas las tbs contienen una llave "tecnica" del tipo int autoincrement (idx), clave primaria en la tb de hechos, Clave primaria unica: trip_id.
clave primaria en la tb dm_daily_kpis, Clave primaria unica: trip_date.
clave primaria en la tb dm_hourly_kpis, Clave primaria compuesta: day_of_week, trip_hour.
clave primaria en la tb dm_zone_kpis, Clave primaria unica: community_area.

Campos derivados: En el modelo se utilizan y/o derivan campos estratégicos desde fact_trips:

trip_date → DATE(trip_start_timestamp)
trip_hour → HOUR(trip_start_timestamp)
day_of_week → DAYOFWEEK(trip_start_timestamp)
avg_velocity_mph → trip_miles / (trip_seconds / 3600)
revenue_per_mile → SUM(fare) / SUM(trip_miles)
Tip penetration → SUM(tips) / SUM(fare)
Credit card mix → % payment_type = 'Credit Card'
Anomalous trip rate → (COUNT(CASE WHEN (trip_miles = 0 AND fare > 0) OR (trip_miles > 100) THEN 1 END) / COUNT(*)) * 100

Supuestos del Modelo

Cada trip_id es único.
Los timestamps están correctamente formateados.
Los valores monetarios son positivos.
trip_miles > 0 salvo casos anómalos.
community_area puede ser NULL y se excluye en agregaciones zonales.
La ventana analítica recomendada es 60 días (procesamiento incremental).

/**********************************************************************************************/
4 Acerca de las metricas:

a) Metrica Total Revenue: Calcula los ingresos totales generados en el período, 
                          Logica usada:SUM(trip_total)	Evalúa salud financiera y crecimiento. 
                          Importancia: Permite decisiones tarifarias y proyecciones.
b) Metrica Total Trips: Calcula el número total de viajes realizados	
                        Logica usada: COUNT(trip_id)	
                        Importancia: Mide demanda. Permite ajustar capacidad operativa.
c) Metrica Average Ticket: Calcula el ingreso promedio por viaje	
                           Logica usada: AVG(trip_total)	
                           Importancia: Mide rentabilidad por transacción.
d) Metrica Revenue per Mile: Calcula el ingreso generado por milla recorrida	
                             Logica usada: SUM(fare) / SUM(trip_miles)	
                             Importancia: Evalúa eficiencia económica del servicio. Permite revisar estructura tarifaria.
e) Metrica Tip Penetration Rate (%):Calcula la proporción de ingresos provenientes de propinas	
                                    Logica usada: (SUM(tips) / SUM(fare)) * 100	
                                    Importancia: Indica comportamiento del cliente y posible nivel de satisfacción.
f) Metrica Credit Card Mix (%): Calcula el	% de viajes pagados con tarjeta	
                                Logica usada: (Viajes tarjeta / Total viajes) * 100	
                                Importancia: Mide nivel de digitalización y riesgo asociado a efectivo.
g) Metrica Average Velocity (mph):Calcula la velocidad promedio por viaje	
                                  Logica usada: AVG(trip_miles / (trip_seconds/3600))	
                                  Importancia: Indicador indirecto de congestión y eficiencia operativa.
h)Metrica Trip Density Index: Calcula el nivel relativo de viajes por hora	
                              Logica usada: COUNT(*) por hora	
                              Importancia: Identifica horas pico. Permite planificar oferta y turnos.
i) Metrica Pickup-Dropoff Balance: Calcula la relación entre recogidas y destinos por zona	
                                   Logica usada: SUM(pickups) / SUM(dropoffs)	
                                   Importancia: Detecta desequilibrios territoriales.
j) Metrica	Anomalous Trip Rate (%): Calcula el	% de viajes con patrones inconsistentes	
                                     Logicas usada: (Viajes anómalos / Total viajes) * 100	Importancia: Indicador de calidad de datos o posible fraude. Permite activar auditorías.

/**********************************************************************************************/
5 Acerca de los dashboard:
Dashboard #1: Salud Financiera y Crecimiento,  tiene como objetivo monitorear la salud financiera y el crecimiento del negocio en el tiempo, funciona como una vista ejecutiva de performance general, enfocada en tendencias y estabilidad del negocio, permitiendo visualizar:

Evolución del revenue, Comportamiento del volumen de viajes, Rentabilidad promedio por viaje, 
Eficiencia económica por milla recorrida.

en cuanto a la audiencia, tiene como objetivo a aquellos interesados de nivel ejecutivo y estrategico.

kpi "Total Revenue": Es el ingreso bruto total generado en el periodo. Es el indicador de volumen de mercado.

kpi "Avg Ticket": Este es el valor promedio que paga un cliente por viaje.

kpi "Revenue per Mile": Indica eficiencia operativa. a traves de el determinamos cuánto dinero se ganas por cada milla recorrida. Es vital para entender si el costo de mover el vehículo (combustible, desgaste, tiempo) está siendo bien compensado.

Grafico de lineas
Eje Izquierdo (Azul - Total Revenue): Muestra los picos de dinero.
Eje Derecho (Naranja - Total Trips): Muestra el volumen de trabajo físico realizado.

Se observa "sincronia", esto quiere decir que, ambas líneas se mueven casi idénticas. Se observa correlación visual entre volumen y revenue, sugiriendo relación directa entre ambas variables.

en cuanto a las decisiones que habilita podemos mencionar evaluacion del crecimiento, ya que permite determinar si existe un crecimiento del revenue acompañao de trips, indica un crecimiento saludable. Tambien permite realizar ajustes tarifarios tomando en cuenta la oscilacion del revenue per mile. Permite tambien gestionar la demanda identificando los dias con mas/menos demanda.

en cuanto a las limitaciones podemos mencionar las ventanas temporales analizadas y la "agregacion" de datos que no permite revisar granuralidad

Dashboard #2: Rentabilidad y Métodos de Pago, tiene como objetivo evaluar la calidad del ingreso, el comportamiento de pago y el nivel de riesgo operativo, tiene un enfoque en rentabilidad cualitativa y control operativo.

en cuanto a la audiencia, tiene como objetivo a aquellos perfiles de direccion financiera, operaciones y control interno.

kpi "Tip Penetration Rate": Indica qué porcentaje del ingreso total proviene de propinas. Un valor puede sugerir que hay oportunidad de mejorar el servicio o incentivar el uso de la app para facilitar las propinas digitales.

kpi "Credit Card Mix %": Indica el porcentaje de pagos con tarjeta de credito, tiene el beneficio de reducir el manejo de efectivo, por lo tanto, disminuye riesgos de robo para los conductores y acelera la liquidación de fondos.

kpi "Anomalous Trip Rate" : Muestra el porcentaje de viajes con datos atípicos (como distancias imposibles o tarifas erróneas). 

Gráfico de Barras (Ingresos por Día)

Este gráfico muestra la distribución de la rentabilidad a lo largo de la semana:

Pico de Fin de Semana (dom y sáb): Se observa claramente que el domingo es el día de mayor rendimiento, seguido del sábado. 
Estabilidad de Entre Semana (lun a vie): Los ingresos se mantienen constantes, con un ligero descenso los martes.

en cuanto a las decisiones que habilita podemos mencionar la posibilidad de implementar una estrategia de medios de pago, reforzando pagos electronicos segun el indicador "Credit Card Mix %", tambien permite realizar controles y auditorias en caso de aumentos significativos en el indicador "Anomalous Trip Rate".

en cuanto a las limitaciones podemos mencionar las ventanas temporales analizadas y la no segmentacion por tipo usuario o zona.

Dashboard #3: Demanda y Disponibilidad (Hourly), tiene como objetivo analizar patrones de demanda y eficiencia operativa por franja horaria y día, permite ademas responder a la pregunta de ¿Estamos alineando correctamente la oferta con la demanda?

en cuanto a la audiencia, tiene como objetivo a aquellos perfiles de direccion operaciones (control de turnos, asignacion de moviles), planeacion balanceo entre oferta y demanda.

kpi "Revenue per Mile": A diferencia del primer tablero, este muestra el ingreso por milla específico para este análisis operativo. Es el indicador de rentabilidad por movimiento.

kpi "Avg Velocity mph": Representa la velocidad promedio de la flota. Un número cercano al promedio histórico se podria catalogar como "saludable"; si este número baja drásticamente, indica congestión severa que afecta directamente a los ingresos por hora.

kpi "Trip Density Index": Mide la concentración de viajes. Un índice alto sugiere que los conductores no tienen que viajar largas distancias en vacío entre un pasajero y otro, lo que maximiza la eficiencia.

Tabla Dinámica (Mapa de Calor)

Cruza los días de la semana con las 24 horas del día.

Zonas de Alta Rentabilidad (Azul oscuro): Se observa una concentración crítica entre las 4:00 AM y las 6:00 AM. Especialmente los días 2, 3, 4 y 5 (martes a viernes), donde la tarifa promedio sube. Esto sugiere una demanda de alta prioridad.

Patrón Nocturno (Hora 0 a 3): Los ingresos se mantienen estables, lo que indica que hay una demanda nocturna constante que justifica mantener turnos activos durante la madrugada.

Caída de la Tarde (Hora 7 y 8): Se nota una reducción en la tarifa promedio (colores más claros). Esto suele ocurrir cuando aumenta la oferta de conductores o cuando los viajes son más cortos y locales (tráfico escolar o laboral de corta distancia).

en cuanto a las decisiones que habilita podemos mencionar el apoyo con la planificacion del personal, tambien podria dar pie a gestionar los precios en horarios y la evaluacion de la congestion vehicular.

en cuanto a las limitaciones podemos mencionar las ventanas temporales analizadas y el desconocimiento de la dispo real de conductores.

Dashboard #4: Inteligencia Geográfica (Zonas), El objetivo es analizar la distribución espacial de la demanda y el ingreso, permitiendo entender: Dónde se concentran las recogidas y entregas,
Qué zonas generan mayor ingreso promedio,Si existen desequilibrios territoriales.

en cuanto a la audiencia, tiene como objetivo a aquellos roles operacionales que realizan planificacion territorial y zonificada, ademas para aquellos comerciales que pueden visualizar campañas por expansion o localizacion.

kpi "Total Recogidas": Representa el volumen total de demanda atendida en el periodo. Es el indicador principal de dónde nace el negocio.

kpi "Total Entregas"": Indica cuántos viajes finalizaron exitosamente. La diferencia o desviacion en comparacion con el indicador anterior puede indicar o sugerir la cantidad de viajes que terminaron fuera de los límites de las "Community Areas" mapeadas o ligeras pérdidas de datos en el GPS al finalizar el trayecto.

Mapa de Burbujas

Este mapa es un análisis de oferta versus demanda por zona:

Tamaño de la Burbuja (pickup_count): Cuanto más grande es el círculo, mayor es la demanda en ese barrio.

Color de la Burbuja (pickup_dropoff_balance):

Tonos mas intensos (Valores altos): Indica zonas donde hay muchas más recogidas que entregas. Son "exportadores" de pasajeros; aquí es donde debes enviar vehículos vacíos constantemente.

Tonos mas claros (Valores bajos): Indica zonas donde terminan más viajes de los que empiezan. Aquí la flota tiende a acumularse y quedar ociosa si no se desplaza.

Gráfico de Barras (Ingreso Promedio por Zona)

Este gráfico clasifica las áreas de la ciudad según su rentabilidad por viaje:

Líderes de Valor (Zonas 76, 47, 56): El área 76 destaca con el ingreso promedio más alto (cercano a los $50). Estas son las zonas de "viaje largo" o tarifas premium.

Consistencia: Las 10 zonas principales mantienen un promedio superior a los $35, lo que indica que, aunque la demanda varíe, el valor percibido por cada viaje en estas comunidades es alto y estable.

/**********************************************************************************************/

Todo el código fue revisado, comprendido y validado manualmente.
6 Acerca del uso de IA, herramientas utilizadas, durante el desarrollo del proyecto se utilizó:

ChatGPT (OpenAI) como asistente para: Refinar redacción de documentación, explorar enfoques de diseño de dashboards, validar decisiones de arquitectura de datos

Prompts utilizados
A continuación se listan ejemplos de prompts relevantes utilizados durante el proceso:

Diseño de dashboards
“¿Qué KPIs serían clave para un dashboard de demanda y disponibilidad en una plataforma de movilidad urbana?”

Arquitectura
“¿Cuál sería una arquitectura eficiente para consumir datos paginados de la API de Socrata y almacenarlos para análisis posterior?”

Chunking en APIs
“¿Cuál es un tamaño recomendado de chunk para consultar la API de data.cityofchicago.org?”

Areas de influencia: Ideación de KPIs, Estructuración conceptual de dashboards, Validación de buenas prácticas en paginación de APIs, Mejora en la claridad de la documentación

/**********************************************************************************************/
7 Acerca de la ejecucion end-to-end
git clone https://github.com/Jorge2018/Data_Engineer.git
cd Data_Engineer
pip install -r requirements.txt
python main.py


Requisitos:
- Python 3.10+
- MySQL 8+
- Base de datos creada previamente

Se usaron las siguientes variables de entorno
DB_USER=root
DB_PASSWORD=xxxxxx
DB_HOST=localhost
DB_PORT=3306
DB_NAME=windycity_cabs
ENDPOINT=https://data.cityofchicago.org/resource/ajtu-isnz.json
SHEET_ID = 1q6H822aF-8RJxCDdgSiJpiDzOJuu3Udz731McODGEX8

Decisiones y trade offs: Se utilizó paginación con chunks de 10000 registros para balancear performance y estabilidad, se priorizó claridad del modelo sobre normalización extrema,se trabajó con agregaciones diarias para optimizar tiempos de dashboard.

Dataset origen dashboard:
"Salud Financiera y Crecimiento", tb origen:dm_daily_kpis, agregacion:Dia
"Rentabilidad y Métodos de Pago", tb origen:dm_daily_kpis, agregacion:Dia
"Demanda y Disponibilidad", tb origen:dm_hourly_kpis, agregacion:Horas
"Inteligencia Geográfica", tb origen:dm_zone_kpis, agregacion:zona

Backlog propuesto: Implementar orquestación, incorporar data quality checks automáticos,implementar carga incremental basada en watermark persistente,agregar particionamiento por fecha en fact_trips, añadir pruebas unitarias para transformaciones críticas,evaluar modelo predictivo de demanda (forecasting)