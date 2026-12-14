"""Análisis fuera de línea del nodo sensor terrestre de IgnisEdge.

Módulos:
    datos           carga de los registros crudos, corrección horaria y etiquetas de las quemas
    caracteristicas cálculo de las características, idéntico al del firmware
    detectores      detector de Mahalanobis y detectores de referencia
    decision        lógica de decisión del firmware (filtro asimétrico e integrador con fuga)
    metricas        métricas por observación y por evento
    lora            tiempo en el aire de un paquete LoRa
"""
