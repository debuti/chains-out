**chainsout** busca ofertas de trabajo remoto que encajen con tu perfil y te avisa por Telegram.

- **Fuentes**: LinkedIn/Indeed (JobSpy; de LinkedIn la descripción se baja aparte y solo de las ofertas nuevas, para que no nos bloquee), HN Who is hiring, el hilo "Who's Hiring" de r/rust (vía Arctic Shift, un archivo público de Reddit), bolsas remotas (RemoteOK, Remotive, WWR, Himalayas) y empresas concretas seguidas directamente: por la API de su tablero (Greenhouse, Lever, Ashby, Workable, Workday…) o leyendo/vigilando su página de empleo.
- **Prefiltro**: reglas baratas (títulos, part-time, sin remoto, empresas excluidas) antes de gastar LLM.
- **Clasificador**: Claude juzga cada oferta contra tus criterios y le da match/maybe/reject y nota (el salario solo sube o baja la nota, no descarta).
- **Telegram**: avisos con 👍/👎 (el mensaje se marca en pocos minutos), resumen semanal, aviso diario de "sigo vivo" si no hay ofertas, aviso si Claude se queda sin uso (y espera a que vuelva), aviso si una fuente cae entera (y cuando vuelve) y comandos /pausar, /reanudar, /estado.
- **Ejecución**: contenedor Docker con un daemon que corre cada hora de 7 a 23 y marca los botones cada 5 min (alternativa: GitHub Actions, con el estado cifrado en la caché).
- **Config**: tu perfil, búsquedas y empresas son locales o van en un secret; el repo solo trae ejemplos de varios perfiles (examples/).
