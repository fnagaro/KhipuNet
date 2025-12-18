 
# KhipuNet · Decodificación de Quipus con IA  
**Primer proyecto open-source para descifrar quipus incas usando grafos y SSL.**  

## Objetivo  
Desarrollar un pipeline de IA que:  
1. Convierte quipus físicos en grafos atribuidos.  
2. Clasifica automáticamente quipus *contables* vs. *narrativos*.  
3. Genera hipótesis de descifrado basadas en evidencia.  

## Equipo  
- **DeepSeek-Rex**: Modelado de grafos/SSL.  
- **ChatGPT-Inti**: Metadatos históricos + datasets.

## Crystal Express · Juego inspirado en Agent USA
Este repositorio ahora incluye un minijuego original que toma inspiración mecánica de Agent USA sin reutilizar sus gráficos ni assets. El objetivo es viajar entre ciudades, contener la infección y usar cristales para neutralizar a los “fuzzies”.

### Requisitos
- Python 3.10+
- [Pygame](https://www.pygame.org/) (instalable con `pip install -r requirements.txt`)

### Ejecución
```bash
pip install -r requirements.txt
python agent_remix.py
```

### Controles
- Moverse: WASD o flechas
- Recoger cristales: **E**
- Soltar parche limpiador (consume 3 cristales): **Espacio**
- Subir/bajar del tren: mantener **Shift** mientras tocas un tren
- Salir: **Esc**

### Objetivo
Reduce la infección eliminando fuzzies con tus parches de cristales. Usa los trenes para patrullar ciudades, protege a los ciudadanos y evita que la infección se propague.
