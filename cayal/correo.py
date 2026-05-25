import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import os

class Correo:
    def __init__(self):
        
        self._destinatario = None
        self._asunto = None
        self._cuerpo = None
        self._remitente = None
        self._contrasena = None
        self._servidor_smtp = 'mail.carnescayal.com'
        self._puerto = 587
        self._archivo_adjunto = None

    # antes de enviar el correo es importante validar que los atributos de clase tengan un valor para disminuir la posibilidad de error
    def algun_atributo_none(self):
        atributos = [self._destinatario, self._asunto, self._cuerpo, self._remitente, self._contrasena, self._servidor_smtp, self._puerto]
        
        return None in atributos

    @property
    def destinatario(self):
        return self._destinatario

    @destinatario.setter
    def destinatario(self, value):
        self._destinatario = value

    @property
    def asunto(self):
        return self._asunto

    @asunto.setter
    def asunto(self, value):
        self._asunto = value

    @property
    def cuerpo(self):
        return self._cuerpo

    @cuerpo.setter
    def cuerpo(self, value):
        self._cuerpo = value

    @property
    def remitente(self):
        return self._remitente

    @remitente.setter
    def remitente(self, value):
        self._remitente = value

    @property
    def contrasena(self):
        return self._contrasena

    @contrasena.setter
    def contrasena(self, value):
        self._contrasena = value

    @property
    def servidor_smtp(self):
        return self._servidor_smtp

    @servidor_smtp.setter
    def servidor_smtp(self, value):
        self._servidor_smtp = value

    @property
    def puerto(self):
        return self._puerto

    @puerto.setter
    def puerto(self, value):
        self._puerto = value

    @property
    def archivo_adjunto(self):
        return self._archivo_adjunto

    @archivo_adjunto.setter
    def archivo_adjunto(self, value):
        self._archivo_adjunto = value

    def enviar_correo(self, prueba=None):
        
        if self.algun_atributo_none():
            print('No hay atributos asignados para el envio del correo.')
            return False
        else:
            
            if prueba:
                print(f'prueba_simulada {self.destinatario} {self.archivo_adjunto}')

            else:
                mensaje = MIMEMultipart()
                mensaje['From'] = self.remitente
                mensaje['To'] = self.destinatario
                mensaje['Subject'] = self.asunto

                mensaje.attach(MIMEText(self.cuerpo, 'plain'))

                if self.archivo_adjunto:
                    for archivo in self.archivo_adjunto:
                        if os.path.exists(archivo):
                            with open(archivo, 'rb') as adjunto:
                                parte_adjunto = MIMEBase('application', 'octet-stream')
                                parte_adjunto.set_payload(adjunto.read())
                                
                            encoders.encode_base64(parte_adjunto)
                            nombre_archivo = os.path.basename(archivo)

                            # Escapar el espacio en blanco en el nombre del archivo adjunto
                            nombre_archivo = nombre_archivo.replace(' ', r'\ ')
                            
                            parte_adjunto.add_header('Content-Disposition', f'attachment; filename= {nombre_archivo}')
                            mensaje.attach(parte_adjunto)
                try:
                    with smtplib.SMTP(self.servidor_smtp, self.puerto) as servidor:
                        servidor.starttls()
                        servidor.login(self.remitente, self.contrasena)
                        servidor.send_message(mensaje)
                        
                    return (True, 'Enviado')
                
                except Exception as e:
                    _error = f"Error al enviar el correo: {e}"
                    print(_error)
                    print(f"remitente: {self.remitente}")
                    print(f"destinatario: {self.destinatario}")
                    print(f"asunto {self.asunto}")
                    return (False, _error)