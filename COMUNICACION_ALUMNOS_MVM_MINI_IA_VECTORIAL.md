# Comunicación para Alumnos y Colegas: Llegaron las **Mini IAs Vectoriales ("Hormigas Digitales")**

Hola a todos:

Queremos contarles una novedad muy práctica del proyecto **POLYDIM-EinsofOS** pensada especialmente para quienes **no tienen experiencia previa programando o configurando IAs**.

### ¿Qué son las Mini IAs Vectoriales (*Hormigas Digitales*)?
Hasta ahora mucha gente llamaba "modelos de lenguaje" (*MLM*) a estas piezas pequeñas, pero en realidad **por dentro no trabajan con palabras ni chats largos**: trabajan directo con **vectores** y micro-instrucciones rápidas (**Mathesis**), pasándose el trabajo en silencio como una colonia de **hormigas digitales**.
¿Qué ganás vos con esto?
- **Menos costo y menos espera:** No necesitás una computadora gigante ni pagar suscripciones caras en la nube.
- **Formatos 100% estándar:** Funcionan igual que cualquier modelo común (`GGUF` o `safetensors`), **sin programas raros ni cargadores especiales**.

---

### ¿Cómo las bajás y las usás en 3 pasos?

1. **Si usás Antigravity (1 solo clic):**
   Descargá el repositorio `https://github.com/AGT1973/polydim-suite` y hacé doble clic en `setup_einsof.bat` (Windows), o pegale al chat de Antigravity:
   > *"Hola, descargué `polydim-suite`. Instalalo ejecutando `python setup_einsof.py` y explicame cómo usar mis modelos."*

2. **Si querés probar un modelo directo en tu PC (1 solo comando gratis con Ollama):**
   Instalá [Ollama](https://ollama.com) y copiá este comando en la terminal:
   ```bash
   ollama run hf.co/Polydim-Einsof/einsof2-glm4-9b-stiefel-gguf:Q4_K_M
   ```
   *(Hugging Face es **100% gratis** para descargar modelos; nunca hace falta pagar ni poner tarjeta en el botón "Deploy".)*

3. **Si ya usás Claude Code, Codex, Cline, OpenCode o Terminal:**
   Ahora podés conectar los modelos estándar directamente con `python -m standard_harness.polydim_standard_cli serve --port 11435` (guía paso a paso en `docs/GUIA_USO_MVM_MINI_IA_VECTORIAL.md`).

Cualquier duda, la vemos en clase o por correo.

Un abrazo,  
**Ariel García Traba** — Cátedra & Proyecto POLYDIM-EinsofOS
