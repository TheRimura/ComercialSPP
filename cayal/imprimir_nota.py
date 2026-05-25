#!/usr/bin/python
# -*- coding: utf-8 -*-

import clr
import sys

clr.AddReference('System')               # Uri, tipos base
clr.AddReference('System.Windows.Forms') # Form, WebBrowser, Application, etc.
clr.AddReference('System.Drawing')       # Font, Color, Size, FontStyle, FontFamily

from System import Uri
from System.IO import File, FileInfo
from System.Drawing import Font, FontFamily, FontStyle, Color, Size
from System.Windows.Forms import (
    Form, FormStartPosition, FormBorderStyle, WebBrowser, Application, Keys, Timer
)

#---------------------------------------------------------------------------
# Requiere:
# from System import Uri
# from System.IO import File
# from System.Drawing import Font, FontFamily, FontStyle, Color, Size
# from System.Windows.Forms import (Form, FormStartPosition, FormBorderStyle,
#                                   WebBrowser, Application, Timer)
#---------------------------------------------------------------------------

class ImprimirNota(Form):
    def __init__(self, archivo, copias=1, retraso_ms=120, timeout_ms=3000, cierre_ms=800):
        # Estado
        self._archivo = archivo
        self._printed = False
        self._started = False
        self._elapsed = 0
        self._retraso_ms = max(40, int(retraso_ms))     # sonda rápida
        self._timeout_ms = max(1000, int(timeout_ms))   # tope de espera
        self._cierre_ms = max(300, int(cierre_ms))      # respiro post-print
        self._copias = max(1, int(copias))              # número de impresiones

        # Form (sin controles de ventana ni teclas para cancelar)
        self.StartPosition = FormStartPosition.CenterScreen
        self.Text = "Imprimir"
        self.MinimizeBox = False
        self.MaximizeBox = False
        self.ControlBox = False
        self.Font = Font(FontFamily("Arial"), 9.0, FontStyle.Bold)
        self.FormBorderStyle = FormBorderStyle.FixedDialog
        self.BackColor = Color.White
        self.ForeColor = Color.Black
        self.Size = Size(320, 80)

        # WebBrowser
        self._wb = WebBrowser()
        self._wb.ScriptErrorsSuppressed = True
        self._wb.AllowNavigation = True
        self._wb.DocumentCompleted += self._on_document_completed
        self.Controls.Add(self._wb)

        # Timers
        self._stabilizeTimer = Timer()
        self._stabilizeTimer.Interval = self._retraso_ms
        self._stabilizeTimer.Tick += self._try_print_if_ready

        self._closeTimer = Timer()
        self._closeTimer.Interval = self._cierre_ms
        self._closeTimer.Tick += self._do_close

        # Inicia navegación cuando el form se muestra
        self.Shown += self._on_shown

    def _on_shown(self, sender, e):
        if self._started:
            return
        self._started = True
        try:
            direccion = Uri(self._archivo) if str(self._archivo).lower().startswith("file:///") \
                       else Uri("file:///" + str(self._archivo).replace("\\", "/"))
            self._wb.Url = direccion
        except:
            self._cerrar_y_limpiar()

    def _on_document_completed(self, sender, e):
        if e.Url != self._wb.Url:
            return
        self._elapsed = 0
        self._stabilizeTimer.Start()

    def _can_print_now(self):
        # ReadyState.Complete == 4 + DOM básico presente
        try:
            if getattr(self._wb, "ReadyState", None) != 4:
                return False
            doc = self._wb.Document
            if doc is None or doc.Body is None or doc.Body.InnerHtml is None:
                return False
            if len(doc.Body.InnerHtml) < 10:
                return False
        except:
            return False
        return True

    def _try_print_if_ready(self, sender, e):
        self._elapsed += self._stabilizeTimer.Interval
        if self._can_print_now() or self._elapsed >= self._timeout_ms:
            self._stabilizeTimer.Stop()
            self._do_print(None, None)

    def _do_print(self, sender, e):
        if self._printed:
            return
        self._printed = True
        try:
            # Impresión silenciosa por ActiveX (sin diálogo, sin cancelar)
            ax = self._wb.ActiveXInstance
            # OLECMDID_PRINT = 6, OLECMDEXECOPT_DONTPROMPTUSER = 2
            for i in range(self._copias):
                ax.ExecWB(6, 2, None, None)
        except:
            # Fallback mínimo
            try:
                for i in range(self._copias):
                    self._wb.Print()
            except:
                pass
        finally:
            self._closeTimer.Start()

    def _do_close(self, sender, e):
        self._closeTimer.Stop()
        self._cerrar_y_limpiar()

    def _cerrar_y_limpiar(self):
        try:
            if self._wb is not None:
                self._wb.Dispose()
        except:
            pass
        try:
            pass
        except:
            pass
        self.Close()
#---------------------------------------------------------------------------