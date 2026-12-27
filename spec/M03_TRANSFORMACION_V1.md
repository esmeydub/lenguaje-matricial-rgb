# M03 v1 — Transformación localizada de regiones

**Base.** Catálogo e interfaces M02 v1, identidades explícitas M01 v1.  
**Ámbito.** Sustitución de una región existente por transacción en un catálogo experimental en memoria.

## Identidad, referencias y autoridad

Cada versión publicada contiene las regiones M02, un número de versión del catálogo, una generación por ID, el resumen de cada definición, el índice inverso de dependencias y la cantidad total de instrucciones. La primera versión y las generaciones iniciales valen cero. El índice inverso asocia un ID con las regiones que lo leen o invocan directamente.

Una edición aporta la versión base del catálogo, el token del objetivo, el reemplazo y un token por cada dependencia directa declarada en el reemplazo. El token es el par (ID simbólico, generación). El conjunto de tokens debe coincidir exactamente con el conjunto de dependencias, sin duplicados. Se rechazan IDs inexistentes, tokens obsoletos y parches sobre una versión anterior. Una invocación publicada sigue enlazada al ID estable de la región. Los tokens se verifican al admitir una edición nueva. Solo la región sustituida aumenta su generación. Los dependientes mantienen su identidad aunque se revaliden y cambien sus resultados o resúmenes.

El anfitrión concede autoridad de edición por ID exacto. Los permisos de ejecución de M02 y los selectores espaciales carecen de autoridad de edición. El reemplazo conserva ID y clase. Para datos se conserva el tipo. Para definiciones se conservan la firma, los efectos, los permisos y el presupuesto declarado. El cuerpo y las dependencias directas pueden cambiar mientras respeten el contrato. Se rechazan también cambios que amplíen autoridad mediante delegaciones incompatibles con M02.

## Validación incremental

1. Admitir el parche contra la versión publicada y crear una vista candidata con el reemplazo.
2. Recorrer el índice inverso anterior desde la región editada hasta obtener el cierre transitivo, incluido el propio objetivo. Las demás regiones reutilizan su validación previa. Se comprueba el límite global de instrucciones mediante el delta de longitud del cuerpo editado.
3. Comprobar el dato reemplazado o los destinos de llamadas y lecturas de la zona afectada. Ordenar las definiciones afectadas topológicamente y rechazar ciclos. Reutilizar los resúmenes de callees externos al cierre y recalcular los restantes con el validador de cuerpos M02. Un presupuesto local válido puede causar un rechazo si el nuevo costo excede la cota de una región dependiente.
4. Actualizar las aristas inversas que corresponden a las dependencias agregadas o retiradas por el objetivo. Avanzar la versión y la generación del objetivo tras completar todas las comprobaciones.

La validación previa garantiza que todo dependiente directo de la zona afectada está dentro de ese cierre. Como solo cambian las aristas salientes del objetivo, un ciclo nuevo debe pasar por el objetivo y volver por regiones que lo alcanzaban previamente. El subgrafo revalidado contiene ese ciclo. Los resultados de las regiones ajenas al cierre siguen sujetos a la validación ya realizada y sus objetos se comparten con la versión anterior.

## Control completo y atomicidad

El control aplica la misma admisión y reconstruye el plan con el validador integral de M02. Vuelve a comprobar el catálogo y genera el índice inverso de todas las regiones. La comparación verifica regiones, generaciones, resúmenes, índice inverso y resultados observables. Si una entrada contiene varios defectos, el orden de diagnóstico puede variar entre rutas.

La publicación usa una sección crítica que abarca lectura de la versión, validación y sustitución de una referencia a una instantánea inmutable. Un rechazo conserva la referencia publicada. Los lectores que ya tienen una instantánea pueden seguir ejecutándola. Dos editores sobre la misma versión pueden competir por el mismo punto de publicación, aunque cambien regiones distintas. El segundo en llegar recibe un rechazo por versión obsoleta y necesita volver a preparar su parche. El perfil ofrece atomicidad dentro del proceso. La persistencia ante caída y la edición de varias regiones requieren contratos posteriores.

La ruta incremental reduce el número de regiones sometidas a validación semántica. Esta implementación aún copia mapas del catálogo para producir la instantánea. El costo de preparar y copiar esos mapas se incluye en la medición. Los bytes cambiados corresponden al tramo entre el prefijo y sufijo comunes de un registro JSON de instrumentación. La medición no incluye la serialización ni el tamaño de metadatos persistidos.
