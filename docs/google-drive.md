# Google Drive en Dolphin (con rclone)

Guía para su informático. El resultado es una carpeta `~/GoogleDrive` que
**es** su Google Drive: Dolphin la enseña en **Lugares**, los PDF que
escanee con el móvil aparecen ahí solos y ella los arrastra a la carpeta de
su asignatura en `~/Estudio`.

## Por qué rclone y no las «Cuentas en línea» de KDE

Fedora 44 KDE trae `kio-gdrive` (Preferencias del sistema → Cuentas en
línea → Google). Ahora mismo no es fiable:

- La [wiki de KDE](https://community.kde.org/KIO_GDrive) avisa de que Google
  no tiene autorizada la API de Drive para la aplicación de KDE.
- Hay quien ve «[esta app está bloqueada](https://discuss.kde.org/t/google-blocks-access-from-dolphin-kio-gdrive/26007)»
  al iniciar sesión.
- Otros cuentan que [deja de funcionar cada semana](https://discuss.kde.org/t/how-to-make-google-drive-work-for-you-for-a-while-at-least/34697)
  y hay que volver a añadir la cuenta.

**rclone** (en los repositorios de Fedora) hace lo mismo de forma robusta:
monta Drive como una carpeta normal y arranca solo al iniciar sesión.
Probado en la VM con Fedora 44: rclone 1.75.2 y fuse3 3.18.3.

## 1. Instalar

```bash
sudo dnf install -y rclone fuse3
```

## 2. Conectar su cuenta (una vez, con la persona delante)

```bash
rclone config
```

Responde así:

| Pregunta | Respuesta |
|---|---|
| `n/s/q>` | `n` (nuevo) |
| `name>` | `gdrive` |
| `Storage>` | `drive` (Google Drive) |
| `client_id>` y `client_secret>` | Enter (vacío: usa el de rclone, verificado por Google) |
| `scope>` | `1` (acceso completo) |
| `service_account_file>` | Enter |
| `Edit advanced config?` | `n` |
| `Use web browser to automatically authenticate?` | `y`: se abre el navegador, entra **la persona con su cuenta de Google** y pulsa «Permitir» |
| `Configure this as a Shared Drive?` | `n` |
| `Keep this "gdrive" remote?` | `y`, y luego `q` para salir |

Comprueba que ve sus archivos: `rclone lsd gdrive:`

> No uses un `client_id` propio creado en Google Cloud salvo que sepas
> publicarlo: en modo «prueba», Google caduca el acceso cada 7 días.

## 3. Montarlo solo al iniciar sesión

```bash
mkdir -p ~/GoogleDrive ~/.config/systemd/user
cat > ~/.config/systemd/user/rclone-gdrive.service <<'EOF'
[Unit]
Description=Google Drive en ~/GoogleDrive (rclone)
Wants=network-online.target
After=network-online.target

[Service]
Type=notify
ExecStart=/usr/bin/rclone mount gdrive: %h/GoogleDrive --vfs-cache-mode full --dir-cache-time 1m --poll-interval 30s
ExecStop=/usr/bin/fusermount3 -u %h/GoogleDrive
Restart=on-failure
RestartSec=10

[Install]
WantedBy=default.target
EOF
systemctl --user daemon-reload
systemctl --user enable --now rclone-gdrive.service
```

`ls ~/GoogleDrive` debería enseñar su Drive.

- `--vfs-cache-mode full`: abrir un PDF en Okular o arrastrarlo funciona
  como con un archivo normal.
- `--poll-interval 30s`: lo que escanea con el móvil aparece en medio minuto.

## 4. Ponerlo a mano en Dolphin

En Dolphin, ve a la carpeta personal, clic derecho en **GoogleDrive** →
**Añadir a Lugares**. Si quieres, cámbiale el icono en Lugares (clic
derecho → Editar).

## Importante

- **No lo montes dentro de `~/Estudio`.** Cada carpeta de `~/Estudio` se
  convierte en una pestaña de asignatura, y Claude trabaja ahí con permiso
  para leer. El flujo es: escanear → aparece en Drive → arrastrar a la
  asignatura → **📷 Digitalizar**.
- El escáner de Drive guarda los PDF en la raíz de «Mi unidad» salvo que
  se elija otra carpeta. Puede ayudarle crear en Drive una carpeta
  «Escaneos» y elegirla al guardar.
- Al arrastrar desde `~/GoogleDrive` a `~/Estudio`, Dolphin pregunta al
  soltar: **«Mover aquí»** lo quita de Drive y **«Copiar aquí»** lo deja
  también en Drive. Explícale la diferencia.

## Si algo falla

| Síntoma | Qué hacer |
|---|---|
| La carpeta está vacía | `systemctl --user status rclone-gdrive` y `journalctl --user -u rclone-gdrive -n 50` |
| «token expired» o «invalid_grant» en el registro | `rclone config reconnect gdrive:` (vuelve a iniciar sesión con su cuenta) y `systemctl --user restart rclone-gdrive` |
| Dolphin dice que el dispositivo está ocupado | `systemctl --user restart rclone-gdrive` |
| Sin internet | Lo que ya se abrió sigue en la caché; el resto, al volver la conexión |

## Quitarlo

```bash
systemctl --user disable --now rclone-gdrive.service
rm ~/.config/systemd/user/rclone-gdrive.service
rclone config delete gdrive
rmdir ~/GoogleDrive
```

No borra nada de su Google Drive: solo desconecta la carpeta.
