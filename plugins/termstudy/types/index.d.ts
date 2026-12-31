export type GestorFase = 'estudio' | 'descanso'

export type GestorPomodoro = {
  fase: GestorFase
  corriendo: boolean
  /** Milisegundos que quedan mientras está en pausa. */
  restanteMs: number
  /** Momento (epoch ms) en que termina la fase si está corriendo. */
  finEn: number
}

export type GestorReloj = { hora: string; fecha: string; dia: string }

/** Duración de cada fase del pomodoro, en minutos. */
export type GestorTiempos = { estudio: number; descanso: number }

/** Lo que comparten todas las pestañas y sesiones (archivo común en disco). */
export type GestorCompartido = {
  pomodoro: GestorPomodoro
  tiempos: GestorTiempos
  hechos: { dia: string; cuenta: number }
}

/** Un botón de skill del panel: dónde va y cómo se llama. */
export type GestorBoton = {
  comando: string
  etiqueta: string
  sitio: 'vista' | 'mas' | 'oculto'
}

/** Un tema del selector 🎨 de la app (de temas.json). */
export type GestorTemaInfo = { id: string; nombre: string }

/** Cómo están las actualizaciones (ts-actualizar estado). */
export type GestorActualizacion = {
  /** La versión nueva que se puede instalar, o ''. */
  nueva: string
  /** Qué enseña el Gestor: nada, actualizando, a medias o falta reiniciar. */
  situacion: '' | 'en-curso' | 'a-medias' | 'reiniciar'
  /** Se instala sola al abrir el Estudio. */
  sola: boolean
}

declare module 'claude-code' {
  interface PluginState {
    'termstudy': {
      reloj: GestorReloj
      ahora: number
      pomodoro: GestorPomodoro
      tiempos: GestorTiempos
      hechosHoy: number
      dato: number
      modelo: string
      esfuerzo: string
      panelAbierto: boolean
      confirmarLimpiar: number
      carpetaPerdida: boolean
      /** «📅 Parcial 1 · Genética · en 12 días», o '' (ver ts-proximo). */
      proximoExamen: string
      /** Botones de skills que salen (de panel.json o del perfil). */
      botonesPanel: GestorBoton[]
      /** Grupo plegable «➕ Más» de los botones de skills. */
      masAbierto: boolean
      /** Solo en la app: los temas del panel 🎨 y el elegido. */
      temas: GestorTemaInfo[]
      temaActual: string
      actualizacion: GestorActualizacion
    }
  }
}
