# La puerta que corres antes de activar

El vigilante mira lo que ya has enviado y te avisa. A esas alturas avisar no sirve de nada.

**La puerta bloquea el lanzamiento.** Comparten comprobaciones y tienen contratos opuestos, y
confundirlos es el fallo que hace que ninguno de los dos funcione.

## 1. Qué hace

`puerta.py` mira tu lista de contactos y los tokens que usa cada paso de tu secuencia, y te
dice **qué porcentaje de contactos completa cada paso** antes de que envíes nada.

Y lo más útil: **cuál es el token que estrangula cada paso**. Casi siempre es el mismo para
varios, así que arreglar uno arregla media secuencia.

| Modo | Sale con | Para qué |
|---|---|---|
| **puerta** (por defecto) | **1** si algo falla | Encadenarlo a tu script de lanzamiento |
| **`--vigilante`** | **0** siempre | El cron diario, que no se puede morir |

## 2. Qué necesita

**Python 3.8 o superior. Nada más.** Solo librería estándar. Sin cuentas, sin tokens, sin
conexión. Le das el CSV de contactos que exportaste y un txt con tu secuencia.

## 3. Cómo se usa

```bash
python3 puerta.py contactos.csv secuencia.txt
python3 puerta.py contactos.csv secuencia.txt --vigilante
python3 puerta.py contactos.csv secuencia.txt --minimo 95
```

Tu `secuencia.txt` es un paso por línea, con los tokens que ese paso usa:

```
1 · Invitación sin nota   | nombre, empresa
2 · Mensaje de apertura   | nombre, empresa, sector
3 · Follow-up con señal   | nombre, senal
```

Y encadenado de verdad:

```bash
python3 puerta.py contactos.csv secuencia.txt && ./lanzar.sh
```

## 4. Qué esperar la primera vez

Con las muestras, sobre 200 contactos:

```
    ✅ 1 · Invitación sin nota    100,0%   cuello: nombre (100,0%)
    ✅ 2 · Mensaje de apertura     94,5%   cuello: sector (94,5%)
    🔴 3 · Follow-up con señal     67,0%   cuello: senal (67,0%)
    🔴 4 · Último toque            62,0%   cuello: senal (67,0%)
```

**NO LANZAR**, y sale con código 1. Los dos pasos que fallan tienen el mismo cuello: `senal`.
Ese es el valor del informe, que no te dice «hay un problema» sino **cuál es y dónde tocarlo**.

Con `--vigilante` verás exactamente lo mismo y saldrá con 0.

## 5. Modo de prueba y topes

**Solo lee.** No lanza nada, no toca ninguna plataforma, no sale a la red y no escribe archivos.
El único efecto que produce es su código de salida, que es justamente el punto.

## 6. Dónde NO funciona

- 🔴 **No audita el texto de los mensajes, y no es una limitación del script.** En la mayoría de
  plataformas la generación es **perezosa**: cada variable nace cuando el contacto llega a su
  paso. En una campaña sin lanzar **no hay texto que auditar**. Lo que existe es la cobertura, y
  eso es lo que mide.
- **Un campo relleno no es un campo correcto.** Si tu columna de señal dice «no encontrado»,
  aquí cuenta como cobertura.
- **No sabe de condiciones ni de ramas.** Si tu paso 3 solo se envía a los que respondieron,
  su cobertura real es otra.
- **El umbral del 90% es un punto de partida, no un hallazgo.** Mide el tuyo: en una secuencia
  con reserva por rol, un 70% puede estar perfectamente bien.
- **Si un token declarado no existe como columna, para y te lo dice.** No lo trata como vacío,
  porque un token que no existe no se rellena nunca: es un paso que fallaría en el 100%.

## 7. Por qué son dos cosas y no una

La tentación es tener un solo script y correrlo en los dos sitios. No funciona, y el motivo es
el código de salida.

**Una puerta que solo informa deja pasar todo.** Si sale con 0 pase lo que pase, tu
`puerta && lanzar` lanza siempre y la puerta es decorativa.

**Un vigilante que bloquea te tumba la automatización.** Si tu cron nocturno corre algo que
sale con 1 cuando encuentra un problema, el cron se marca como fallido, y en cuanto pase dos
veces alguien lo desactiva. Y entonces te quedas sin vigilante justo cuando hay problemas.

Por eso aquí son **el mismo cálculo con dos contratos**. Las comprobaciones se comparten
a propósito, para que no puedan divergir. Lo que no se comparte es qué pasa cuando fallan.

> Y una consecuencia de esto que conviene tener escrita: **el vigilante nunca sustituye a la
> puerta.** Si te descubres pensando «da igual, ya lo verá el vigilante mañana», lo que estás
> diciendo es que aceptas mandar mal los mensajes de hoy.
