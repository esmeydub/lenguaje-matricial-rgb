# Plan Maestro de MRG — Adenda de propósito

Esta adenda incorpora la definición propuesta por el fundador al [Plan Maestro fundacional](PLAN_MAESTRO.md). Aclara a quién va dirigido el lenguaje y cómo evaluar el diseño.

## Definición oficial

> MRG es un lenguaje de programación matricial binario de propósito general, concebido prioritariamente para ser utilizado por inteligencias artificiales como programadoras.
>
> Su unidad fundamental de expresión es el píxel RGB888, aprovechando cinco componentes de información: X, Y, R, G y B, así como sus relaciones estructurales y jerárquicas.
>
> Su objetivo es permitir la creación de cualquier clase de software mediante compilación nativa, seguridad de memoria constitutiva y una arquitectura de expresión independiente de la sintaxis textual humana.
>
> MRG no pretende crear una inteligencia artificial, sino proporcionar a las inteligencias artificiales existentes una nueva herramienta de programación.

## Qué implica para el diseño

Una IA existente es la programadora. Usa MRG para leer, escribir, combinar, ampliar y corregir programas. El compilador valida tipos, propiedad de memoria, efectos y permisos, y genera código máquina para la arquitectura objetivo. Una aplicación administrativa, un servidor o un sistema como DataCore pueden ser resultados de ese flujo.

R, G y B codifican 24 bits por píxel, con 16 777 216 valores RGB posibles. X e Y ubican el píxel en la matriz y aportan relaciones cuando el perfil las define. Las regiones pueden formar jerarquías y contener referencias tipadas. La profundidad de esas estructuras depende de las reglas y los presupuestos del perfil.

## Qué implica para las pruebas

La tarea de referencia pone a la IA a programar directamente con MRG. Debe entender un programa existente, usar la información de sus regiones, ampliarlo, localizar una corrección y verificar el comportamiento. Se pueden medir las regiones inspeccionadas y modificadas, los errores, los intentos de reparación y el resultado de las pruebas. El [ejercicio práctico de M04](../evidence/M04_PRACTICA_ESTADO.md) registra una primera aplicación de este criterio.

Las pruebas de salida estructurada sirven para evaluar el constructor. Las metas del lenguaje se evalúan con programas ejecutables y evidencia de mantenimiento, composición, seguridad y rendimiento. Los objetivos de densidad y aprovechamiento de CPU, GPU y NPU se demostrarán con comparaciones controladas.
