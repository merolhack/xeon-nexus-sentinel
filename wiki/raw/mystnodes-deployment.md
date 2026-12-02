---
type: system
title: "Despliegue de Nodos MystNodes en Windows 11 y AlmaLinux 9"
description: "Guía operativa para instalar, vincular mediante API Key y verificar nodos de ancho de banda Mysterium Network (MystNodes) en estación de trabajo Windows 11 (nativo) y servidor headless AlmaLinux 9 (Docker)"
tags: [mystnodes, mysterium, depin, windows11, almalinux9, docker, hp-proliant, okf]
created: 2026-12-01
updated: 2026-12-01
status: stable
stale_after: 2027-06-01
sources:
  - resource: https://my.mystnodes.com/setup-node
    title: MystNodes Node Operator Portal
  - resource: https://help.mystnodes.com/en/articles/8006125-node-ui-management
    title: MystNodes Node UI Management Guide
  - resource: https://help.mystnodes.com/en/collections/2590936-tequilapi-and-cli-mystnodes-help-center
    title: Mysterium CLI & TequilAPI Documentation
---

# Despliegue de Nodos MystNodes en Windows 11 y AlmaLinux 9

## 1. Resumen Arquitectónico y Estrategia Multi-ISP

Para maximizar el rendimiento de red sin degradar los recursos de cómputo ni duplicar direcciones IP residenciales, el despliegue se divide según la naturaleza de cada nodo físico:

| Nodo Físico | Sistema Operativo | Método de Despliegue | Puerto Local (Node UI) | Justificación Técnica |
| :--- | :--- | :--- | :--- | :--- |
| **Laptop THUNDEROBOT ZERO** (`laptop-node`) | Windows 11 Pro | Instalador nativo (`MystNodes Launcher`) | `http://localhost:4449` | Evita la sobrecarga de RAM y el doble NAT de WSL2/Docker Desktop; mejora el *NAT traversal* sobre la IP residencial primaria. |
| **Servidor HP ProLiant ML150 G6** (`hp-server-node`) | AlmaLinux 9 (Headless) | Contenedor Docker (`mysteriumnetwork/myst:latest`) | `http://192.168.137.50:4449` | Aísla los túneles WireGuard del sistema operativo anfitrión, no requiere entorno gráfico y garantiza persistencia de identidad (`keystore`). |

---

## 2. Requisitos Previos y Obtención de API Key

Antes de instalar en cualquiera de los dos equipos, obtén tu identificador de operador desde el portal web:

1. Accede a `https://my.mystnodes.com/me` (menú inferior izquierdo → perfil de usuario → **Settings**).
2. En el panel **API Key**, haz clic en el ícono de copiar situado junto al botón **Reveal**.
3. *(Opcional para cobros)* En el apartado **Wallet Address**, registra una dirección compatible con la red **Polygon** (los pagos automáticos se liquidan a partir de `5 MYST`).

> ⚠️ **Seguridad:** Nunca almacenes tu API Key ni el contenido del directorio `.mysterium/keystore` dentro del repositorio Git.

---

## 3. Instalación en Windows 11 Pro (Instalador Nativo)

Aplicable a [Nodo de Trabajo: Laptop THUNDEROBOT ZERO](/wiki/entities/thunderobot-laptop-node.md).

### 3.1. Descarga e Instalación
1. Ingresa a `https://my.mystnodes.com/setup-node` y selecciona la tarjeta **Windows** (`Download + guide`).
2. Ejecuta el instalador oficial (`MystNodes Launcher`, editor *NetSys Inc.*, origen `release-assets.githubusercontent.com`) con la opción **Iniciar cuando esté listo** marcada.
3. Permite el acceso en el Firewall de Windows cuando el sistema lo solicite para habilitar el tráfico UDP/WireGuard.

### 3.2. Vinculación (Clickboarding) y Verificación
1. El asistente abrirá automáticamente el navegador en `https://my.mystnodes.com/clickboarding` mostrando tu correo (`merolhack@gmail.com`) y la dirección de identidad generada (`0x...`).
2. Haz clic en **Confirm** para vincular el nodo mediante el protocolo `mystnode://clickboarding/` sin necesidad de ingresar manualmente la API Key.
3. **Verificación:** Al pulsar **Open MystNodes** en la pantalla final (*3 of 3 - MystNode setup complete*), la aplicación de escritorio debe mostrar el indicador verde **Online** y el inicio automático queda gestionado en *Windows Settings > Apps > Startup*.

---

## 4. Instalación en AlmaLinux 9 Headless (Docker)

Aplicable a [Nodo Físico: Servidor HP ProLiant ML150 G6](/wiki/entities/hp-server-node.md) y compatible con [Topología de Red Autónoma: Repetidor AC1200 y Multi-ISP](/wiki/systems/dual-wan-and-repeater-network-topology.md).

### 4.1. Preparación del Motor Docker y Persistencia
Conéctate por SSH al servidor (`192.168.137.50`) con una cuenta con privilegios `sudo` y ejecuta:

```bash
# 1. Instalar Docker Engine si aún no está presente en AlmaLinux 9
sudo dnf config-manager --add-repo [https://download.docker.com/linux/centos/docker-ce.repo](https://download.docker.com/linux/centos/docker-ce.repo)
sudo dnf install -y docker-ce docker-ce-cli containerd.io
sudo systemctl enable --now docker

# 2. Crear directorio persistente para identidad criptográfica (keystore)
mkdir -p ~/.mysterium

# 3. Descargar la imagen oficial más reciente (v1.36.0+ recomendada por seguridad)
sudo docker pull mysteriumnetwork/myst:latest