# 🚗 PROPUESTA DE CORREO DIDÁCTICO PARA CARLOS GIL (PROYECTO CARLOS-CYC)
**Para:** Carlos Gil (`cegactuario@gmail.com`)  
**De:** Ariel García Traba (`polydim.cla@gmail.com` / `ariel.garcia.traba@gmail.com`)  
**Asunto:** Carlos: te lo paso en criollo (como armar un auto de carreras con la IA) — Qué es Fine-Tuning, QLoRA y cómo lo preparamos para nosotros

---

Hola Carlos, ¿cómo andás?

Sé que el documento técnico anterior te sonó a chino básico o a manual de la NASA. Tenés toda la razón del mundo: vos sos actuario, no programador ni físico cuántico, y no tenés por qué fumarte fórmulas ni jerga de computación. 

Así que borrón y cuenta nueva. Te lo voy a explicar como si estuviéramos en el taller mecánico de un amigo, tomando unos mates al lado de un auto que estamos preparando para salir a correr un rally.

Miralo de esta manera:

---

### 1. El auto que viene de fábrica (El Modelo Base de IA)

Imaginate que te vas a una concesionaria y te comprás un auto de serie recién salido de fábrica: un sedán familiar grande de 2.000 kilos. 
Viene con todo:
* Asientos traseros para los chicos.
* Aire acondicionado y calefacción.
* Una radio enorme con pantalla.
* Rueda de auxilio, alfombras pesadas y portaequipajes en el techo.

Ese auto es la **Inteligencia Artificial estándar** (como vienen los modelos de Meta, Google o los chinos de DeepSeek). Es un bicho enorme, pesado y generalista. Sabe hacer de todo un poco: te cuenta un chiste, te traduce del italiano, te dice la capital de Madagascar o te escribe una poesía. 

Pero si nosotros queremos ese auto para **correr una carrera de autos en el barro o calcular balances de siniestros actuariales a 200 km/h**, ese auto familiar así como viene no sirve: es pesado, lerdo, consume un tanque de nafta por cuadra y en la primera curva cerrada se va de trompa.

```text
       [ AUTO FAMILIAR DE FÁBRICA — 2.000 KG ]
       ┌─────────────────────────────────────────────────────┐
       │ [Radio]  [Asientos]  [Aire]  [Auxilio]  [Alfombras] │
       │ Sabe de cocina, historia, poesía y chistes...       │
       │ Gasta 30 litros de nafta cada 100 metros.           │
       └─────────────────────────────────────────────────────┘
```

---

### 2. ¿Qué es hacer "Fine-Tuning"? (Llevarlo al taller de competición)

Hacer **Fine-Tuning** (ajuste fino) es meter ese auto familiar al taller para **convertirlo en un auto de carreras para nuestro circuito**. 

No queremos que la máquina sepa escribir poesías sobre el otoño; queremos que agarre tus tablas de mortalidad, tus pólizas de seguros, tus reservas matemáticas y tus cálculos de riesgo y los resuelva en un pestañeo sin equivocarse un solo centavo.

---

### 3. El detonante: Lo que nos pasó con Sebastián y el servidor

Acá está la clave de por qué tuvimos que dar este salto:

Te acordás de lo que nos comentó **Sebastián**, cuando intentó levantar un modelo local estándar en el servidor y **el servidor directamente no lo dejó**. 

¿Por qué pasó eso? Porque un modelo local estándar es como querer meter un camión con acoplado adentro del garage de una casa:
* Te pide placas de video de servidores de 15.000 dólares.
* Pide 40 o 64 GB de memoria dedicada solo para arrancar.
* El servidor de Sebastián se plantó, se quedó sin nafta (memoria) y dijo: *"muchachos, esto acá no entra ni a palos"*.

A partir de ese freno que nos marcó Sebastián, nos quedó claro que **no podíamos insistir con la fuerza bruta de los modelos locales estándar**. Teníamos que ser más inteligentes que las grandes corporaciones: teníamos que pasar a **Fine-Tuning quirúrgico con QLoRA**.

---

### 4. ¿Qué es QLoRA? (Desarmar lo que sobra y ponerle un chip de inyección de 200 gramos)

Acá es donde entra la magia de lo que estamos haciendo nosotros: **QLoRA**.

En vez de obligar al servidor a cargar un camión inviable, aplicamos dos trucos de taller mecánico brillante:

1. **La "Q" (Cuantización = Achicar el motor de serie):**
   Al motor original del auto **no lo tocamos ni lo fundimos**. Le ponemos un precinto y lo dejamos congelado. Pero para que no pese tanto en la memoria de la computadora, le "achicamos el tamaño de los tornillos" (pasamos de piezas pesadas de 16 bits a 4 bits). El motor hace exactamente lo mismo, pero ahora ocupa un cuarto del espacio. ¡Ahora sí entra en el servidor de Sebastián sin chistar!

2. **El "LoRA" (La cajita negra / Chip de competición atornillado al costado):**
   En vez de fabricar un motor nuevo, le agregamos al costado una cajita electrónica chiquita —un chip de inyección programable— que pesa apenas **el 1% del auto**. 
   Toda la sabiduría actuarial nueva (tus fórmulas, tus matrices de riesgo, tu experiencia) la grabamos **únicamente en ese chip chiquito**. 

El motor original aporta la fuerza bruta (el lenguaje), pero **el chip chiquito es el que manda y le dice exactamente cómo acelerar en nuestras curvas**.

```text
       LA FORMA NUESTRA (QLoRA):
       ┌────────────────────────┐      ┌─────────────────────────┐
       │   MOTOR ORIGINAL       │  +   │   CHIP DE COMPETICIÓN   │
       │   (Congelado, 4 bits)  │      │   (LoRA: Pesa el 1%)    │
       │   Aporta la fuerza     │      │   Aporta tu conocimiento│
       │   Entra en el servidor │      │   Diseñado para Carlos  │
       └────────────────────────┘      └─────────────────────────┘
                   │                                │
                   └───────────────┬────────────────┘
                                   ↓
                   [ UN MISIL AFINADO A $0 COSTO ]
```

---

### 5. ¿Qué es QLoRA v3? (Vaciar el auto por dentro: alivianar al mango)

En el taller de competición, lo primero que hace el mecánico de verdad es tirar a la basura todo lo que no sirve para correr:
* Arranca los asientos traseros.
* Desconecta el aire acondicionado y la radio.
* Tira la rueda de auxilio y las alfombras.

En una IA común, para hacerle una pregunta, tenés que meterle un "discurso previo" de 1.200 palabras (el famoso *system prompt* que dice: *"Hola, sos un experto actuario recibido con honores, que trabaja en Buenos Aires, que sabe de matemática..."*). 
**Eso es peso muerto.** Es nafta que se quema al cohete antes de que el auto empiece a moverse.

En **QLoRA v3**, le sacamos todo ese palabrerío. Le grabamos la pista en el chip. Cuando querés que la máquina trabaje, no le das una charla motivacional de 10 minutos: tocás **un solo botón de arranque directo en el tablero** (el switch `<|einsof|>`) y el motor sale arando en primera con tus datos.

---

### 6. ¿Qué es el "Residual Splice" (Inyección Directa en el Cilindro)?

Antes, para meterle la información al modelo, se la metían por el caño del filtro de aire en el techo (la famosa "Capa 0"). El aire tenía que viajar por 30 cañerías antes de llegar al fuego del motor, y en el camino se llenaba de hollín y mugre (por eso en las primeras pruebas de Kaggle salían símbolos raros y caracteres chinos).

Nosotros pusimos un **inyector piezoeléctrico directo en la cámara de combustión** (la penúltima capa, $L-2$). La información entra pura, sin intermediarios, donde el motor está con la máxima compresión.

```text
   ANTES (Por el techo):
   Dato ──> [Filtro] ──> [Caño 1] ──> [Caño 2] ... ──> [Mugre / Fallas] ──> Motor

   AHORA (Inyección Directa):
   Dato ──────────────────────────────[DIRECTO AL CILINDRO]──────────────> ¡FUEGO!
```

---

### 7. ¿Qué es la "Variedad de Stiefel y Procrustes" (Alineación y Balanceo Láser)?

Si vos le ponés un motor con 500 caballos de fuerza a un auto pero tenés las cuatro ruedas chuecas y la caja de cambios patina:
* El motor ruge, pero las cubiertas patinan.
* Se llena todo de humo.
* El auto no avanza un metro y terminás estampado contra el guardarraíl.

En matemática, la **Variedad de Stiefel** y el método de **Procrustes** son el equivalente exacto a la **máquina de alineación láser 3D de las ruedas**:
* Hacen que las piezas calcen perfecto milímetro a milímetro.
* Garantizan que no haya fricción ni energía desperdiciada (lo que nosotros medimos como "defecto menor a $10^{-15}$", es decir: cero patinada de ruedas).
* Todo el caballaje del motor va directo a las ruedas y al pavimento.

---

### 8. Resumen para llevarse a casa

| En el Taller Mecánico | En Nuestra Inteligencia Artificial | Para Qué Sirve en CARLOS-CYC |
| :--- | :--- | :--- |
| **Auto de serie recién salido de fábrica** | Modelo base (Qwen, Llama o DeepSeek) | Tiene la base del idioma, pero no sabe tus números. |
| **Preparar el auto para correr** | Fine-Tuning | Que la máquina entienda tu negocio de seguros y finanzas. |
| **El camión que no entró en el taller** | Bloqueo que tuvo Sebastián con el servidor | La prueba de que un modelo pesado estándar era inviable. |
| **No fundir el motor: ponerle un chip de 200g** | QLoRA (Cuantización + LoRA) | Nos permite probar gratis y ver si el cerebro aprende. |
| **Vaciar los asientos y la radio (Alivianar)** | QLoRA v3 (Cero tokens de preámbulo) | Arranca instantáneo sin gastar tiempo en discursos. |
| **Inyección directa al cilindro** | Residual Stream Splice | Cero errores de transmisión ni datos corruptos. |
| **Alineación láser de ruedas para no patinar** | Geometría de Stiefel & Procrustes | Precisión matemática exacta sin números inventados. |
| **Cortar el motor con un hacha a 3 cilindros** | Poda a SLM (Small Language Model) | Que entre y vuele en el servidor modesto de CYC. |

---

### 9. La advertencia sobre el servidor de CYC y el "Plan Machetazo" (SLM en 2 etapas)

Acá viene la parte más importante de la estrategia y los números reales de plata:

#### Etapa 1: La prueba en Kaggle a costo $0 USD
Ahora mismo estamos haciendo la prueba de 4 horas con **QLoRA** en Kaggle (que nos da computadoras potentes gratis). ¿Para qué? Para verificar si el chip aprende bien tus fórmulas actuariales sin gastar un solo peso. 

**Pero ojo con esto:**
Incluso con el chip de QLoRA, el auto base sigue siendo un auto mediano. Existe la posibilidad real de que **el servidor de CYC tampoco tenga la fuerza suficiente para moverlo de forma fluida** si no tiene una placa de video dedicada.

#### Etapa 2: Si la prueba anda, le metemos el hacha (Fabricar el SLM)
Si confirmamos que el chip piensa bien y resuelve tus cálculos, pasamos a la segunda etapa: **el machetazo**. 

En vez de dejar el motor mediano con el chip al costado, agarramos el hacha y cortamos el motor por la mitad: lo convertimos en un **SLM (Small Language Model)**, un motorcito de competición chiquito (de 1.500 millones de parámetros) que vuela y entra cómodo en cualquier servidor modesto como el de CYC sin ahogarlo.

#### ¿Por qué esto no se puede hacer en Kaggle y cuánto cuesta de verdad?
Hacer ese corte quirúrgico con el hacha (la poda y destilación de tensores) requiere mucha memoria de golpe y herramientas pesadas que Kaggle no te da gratis porque te corta la sesión a las pocas horas. 

Para hacer eso, **no hace falta comprar ningún servidor de 20.000 dólares**. Lo que se hace es **alquilar una bestia en la nube únicamente por unas pocas horas**:

* **¿Cómo funciona?** Se alquila un servidor de alta gama (en plataformas como RunPod, Lambda o Alibaba) con una placa de video monstruosa.
* **¿Cuánto tiempo se usa?** Solamente **3 a 5 horas**.
* **¿Cuánto cuesta?** Esas máquinas se pagan por hora de reloj: salen entre **1,50 y 2,50 dólares la hora**.
* **Costo total del trabajo:** Son entre **10 y 15 dólares en total** (literalmente lo que te sale pedirte una pizza o dos cafés).

Una vez que en esas 4 horas el hacha cortó el motor y dejó el **SLM chiquito y perfecto**, apagamos el servidor alquilado, no se gasta un dólar más en la vida, y nos traemos el archivo livianito al servidor de CYC para que corra **los 365 días del año a costo cero**.

---

### ¿En qué estado estamos hoy?

Ya tenemos el auto alivianado, el motor con su inyección directa calibrada y las ruedas alineadas por láser en el banco de pruebas. 

El próximo paso es salir a la pista: meterlo a una prueba de 4 horas de aceleración continua para que el chip absorba todos los circuitos de tu especialidad actuarial.

Cualquier duda, decime y nos tomamos un café o una videollamada y te muestro el tablero en marcha.

Un abrazo grande,  
**Ariel**
