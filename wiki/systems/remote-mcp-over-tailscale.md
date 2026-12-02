---
title: "Servidores MCP remotos sobre Tailscale"
type: system
description: "Arquitectura para conectar VS Code Copilot a un endpoint MCP HTTP privado en una tailnet"
tags: [mcp, tailscale, vscode, copilot, remote-access, security]
created: 2026-11-30
updated: 2026-11-30
status: draft
---

# Servidores MCP remotos sobre Tailscale

## Evidencia y estado actual

Las capturas del 2026-11-30 muestran dos dispositivos conectados a la tailnet: Android y Windows 11. No muestran el HP/AlmaLinux ni un endpoint MCP. No se registran aquí el correo ni las direcciones Tailscale visibles.

La conexión a Tailscale crea conectividad IP privada entre dispositivos autorizados; no instala ni convierte un servidor MCP. El estado Connected no confirma que una aplicación escuche, que el firewall permita el puerto ni que VS Code pueda usar sus herramientas.

## Elegir el transporte MCP correcto

- **stdio:** VS Code inicia el proceso MCP localmente y se comunica por entrada/salida estándar. No escucha un puerto TCP y no puede hacerse accesible con `tailscale serve` por sí solo.
- **HTTP remoto:** el MCP server implementa un endpoint HTTP compatible con MCP, preferentemente Streamable HTTP. VS Code puede conectarse a una URL de servidor remoto.
- **Puente stdio a HTTP:** requiere un proxy/adapter separado. No es una función de Tailscale; antes de usarlo hay que revisar quién mantiene el puente, su autenticación y qué herramientas expone.

Tailscale Serve es un reverse proxy privado para publicar un servicio HTTP local dentro de la tailnet, con HTTPS. No implementa el protocolo MCP ni transforma stdio en HTTP. **Tailscale Funnel no es apropiado** para este caso porque expone el servicio a Internet.

## Diseño recomendado para Windows o AlmaLinux

1. Instala y conecta Tailscale en el equipo que ejecutará el MCP server. Las capturas actuales no prueban que AlmaLinux esté enrolado.
2. Usa un MCP server que implemente HTTP compatible y escucha solo en loopback, por ejemplo `127.0.0.1:3000`; el puerto y la ruta dependen del servidor real.
3. En el mismo equipo, publica ese servicio de forma privada con Tailscale Serve. Ejemplo conceptual, solo después de instalar y configurar el MCP HTTP server:

   ```bash
   sudo tailscale serve --https=443 http://127.0.0.1:3000
   ```

   En Windows ejecuta Tailscale Serve desde una consola elevada según la instalación. Comprueba el estado con `tailscale serve status`. El endpoint público dentro de la tailnet tendrá un nombre HTTPS de Tailscale; usa la ruta MCP que documente el servidor, no supongas que siempre es `/mcp`.
4. Aplica una política Tailscale de mínimo privilegio para que solo los clientes previstos lleguen al host y puerto del servicio. Conserva además autenticación y autorización a nivel de aplicación si las herramientas permiten leer o cambiar archivos, administrar sistemas o ejecutar acciones.
5. En VS Code, agrega el endpoint como MCP remoto HTTP mediante **Chat: Open Customizations → MCP Servers → Add Server → HTTP**. Alternativamente, la configuración nativa de Copilot usa un archivo personal `~/.copilot/mcp-config.json` o `.mcp.json` en la raíz del workspace. No copies el formato heredado `.vscode/mcp.json`/`servers` para una configuración nueva de Copilot.

Ejemplo de forma para la configuración nativa; sustituye el host y la ruta por los datos reales del servicio. No contiene credenciales:

```json
{
  "mcpServers": {
    "xeonRemote": {
      "type": "http",
      "url": "https://<magicdns-fqdn>/<ruta-mcp>",
      "tools": ["<herramienta-de-solo-lectura>"]
    }
  }
}
```

La configuración **Copilot Global** es personal al host donde se ejecuta el harness; no se sincroniza automáticamente con otra computadora ni se reenvía a una sesión remota. Configura el MCP en el entorno de ejecución que realmente use VS Code/Copilot.

## Qué significa para Android

La app Tailscale del Android permite que el teléfono llegue a servicios privados permitidos por la tailnet; no convierte el teléfono en un cliente MCP ni inicia llamadas de herramientas desde Copilot. El dashboard del proyecto ahora incorpora una consola de prompts para el agente local de Ollama por Tailscale Serve. Esa ruta es inferencia de texto, no MCP y no ejecuta shell. El agente debe configurarse en el nodo que ejecuta Ollama antes de que la consola funcione; la implementación en el repositorio aún no demuestra conectividad desde el teléfono.

Si el MCP solo es necesario para una sesión de desarrollo en VS Code, es más simple mantener el servidor stdio en el mismo entorno donde corre el harness. Reserva el endpoint HTTP por Tailscale para el caso real de acceso entre hosts.

## Validación antes de usar

- Verifica que Windows y el host MCP aparecen conectados en la misma tailnet y que la política permite solo el acceso requerido.
- Comprueba `tailscale serve status` en el host, que el servicio responda en loopback y que la URL HTTPS resuelva desde Windows.
- En VS Code, usa una llamada MCP de solo lectura y revisa que aparezca el tool call del servidor correcto. Una respuesta plausible sin llamada de herramienta no confirma conectividad.
- No habilites Funnel, no abras el puerto del router y no publiques el listener MCP en `0.0.0.0` sin una necesidad y controles revisados.
- No hay una prueba de MCP ejecutada en esta tarea; el análisis de capturas confirma solo la conectividad de Android y Windows en Tailscale.

## Fuentes oficiales

- [Tailscale Serve](https://tailscale.com/docs/reference/tailscale-cli/serve)
- [Control de acceso de Tailscale](https://tailscale.com/docs/features/access-control)
- [Agregar y usar servidores MCP en VS Code](https://code.visualstudio.com/docs/agent-customization/mcp-servers)
- [Referencia de configuración MCP de Copilot](https://code.visualstudio.com/docs/agents/reference/mcp-configuration)

Véase también [remote-prompt-dispatch.md](./remote-prompt-dispatch.md) para el flujo separado de inferencia remota desde el dashboard.
