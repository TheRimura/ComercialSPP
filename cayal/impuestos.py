from decimal import Decimal, ROUND_HALF_UP, getcontext

# Precisión interna alta
getcontext().prec = 28

# Helpers de redondeo
Q6 = Decimal('0.000001')
Q2 = Decimal('0.01')

def q6(x) -> Decimal:
    return (Decimal(x)).quantize(Q6, rounding=ROUND_HALF_UP)

def q2(x) -> Decimal:
    return (Decimal(x)).quantize(Q2, rounding=ROUND_HALF_UP)

# Tasas por defecto (fallback)
IVA_DEF = Decimal('0.16')
IEPS_8  = Decimal('0.08')
RET_ISR_125 = Decimal('0.0125')
IEPS_6  = Decimal('0.06')

# satcfdi (opcional)
try:
    import satcfdi  # noqa
    SATCFDI_OK = True
except Exception:
    SATCFDI_OK = False


class Impuestos:
    """
    Cálculo de impuestos por partida + agregación de documento (regla híbrida)
    con INFERENCIA automática del escenario de suma y snap anti-centavo.
    """

    IEPS_CUOTAS_FALLBACK = {
        18: Decimal('1.5409'),
        19: Decimal('3.0818'),
        20: Decimal('11.6646'),
    }

    # Unidades
    UNIDADES_PIEZA = {'H87'}  # pieza
    UNIDADES_PESO  = {'KGM'}  # kilogramo

    # Política de decimales en cantidad (consistencia operativa)
    MAX_DEC_PESO     = 3  # KGM ~ báscula
    MAX_DEC_NO_PESO  = 0  # piezas enteras

    def __init__(self):
        self.precio = Decimal('0')
        self.cantidad = Decimal('0')
        self.clave_unidad = ''
        self.clave_sat = ''

    # ------------------------
    # Helpers internos
    # ------------------------
    @staticmethod
    def _to_decimal(v):
        return v if isinstance(v, Decimal) else Decimal(str(v))

    @staticmethod
    def _decimals_of(d: Decimal) -> int:
        t = d.as_tuple()
        exp = t.exponent
        return 0 if exp >= 0 else -exp

    def _validar_claves_sat(self, clave_sat: str, clave_unidad: str):
        if not SATCFDI_OK:
            return
        # hook opcional
        pass

    def _resolver_con_satcfdi(self, clave_sat: str, clave_unidad: str):
        if not SATCFDI_OK:
            return None
        try:
            return {
                'iva_rate': IVA_DEF,
                'ieps': {'tipo': None, 'rate': None, 'cuota': None},
                'base_iva_incluye_ieps': True,
                'retenciones': {},
            }
        except Exception:
            return None

    def _forzar_por_tax_type(self, tipo_impuesto_id: int, cfg: dict) -> dict:
        forced = {
            'iva_rate': self._to_decimal((cfg or {}).get('iva_rate', '0')),
            'ieps': {
                'tipo': ((cfg or {}).get('ieps', {}) or {}).get('tipo'),
                'rate': ((cfg or {}).get('ieps', {}) or {}).get('rate'),
                'cuota': ((cfg or {}).get('ieps', {}) or {}).get('cuota'),
            },
            'base_iva_incluye_ieps': bool((cfg or {}).get('base_iva_incluye_ieps', True)),
            'retenciones': (cfg or {}).get('retenciones', {}),
        }

        if tipo_impuesto_id == 10:
            forced['iva_rate'] = Decimal('0')
            forced['ieps'] = {'tipo': None, 'rate': None, 'cuota': None}
            forced['base_iva_incluye_ieps'] = False

        elif tipo_impuesto_id == 15:
            forced['iva_rate'] = Decimal('0')
            forced['ieps'] = {'tipo': 'porcentaje', 'rate': IEPS_8, 'cuota': None}
            forced['base_iva_incluye_ieps'] = False

        elif tipo_impuesto_id == 16:
            forced['iva_rate'] = IVA_DEF
            forced['ieps'] = {'tipo': 'porcentaje', 'rate': IEPS_8, 'cuota': None}
            forced['base_iva_incluye_ieps'] = True

        elif tipo_impuesto_id in (18, 19, 20):
            cuota = self.IEPS_CUOTAS_FALLBACK[tipo_impuesto_id]
            forced['iva_rate'] = IVA_DEF
            forced['ieps'] = {'tipo': 'cuota', 'rate': None, 'cuota': cuota}
            forced['base_iva_incluye_ieps'] = True

        elif tipo_impuesto_id == 5:
            forced['iva_rate'] = IVA_DEF
            forced['ieps'] = {'tipo': None, 'rate': None, 'cuota': None}
            forced['base_iva_incluye_ieps'] = False

        elif tipo_impuesto_id == 22:
            forced['iva_rate'] = IVA_DEF
            forced['ieps'] = {'tipo': 'porcentaje', 'rate': IEPS_6, 'cuota': None}
            forced['base_iva_incluye_ieps'] = True

        return forced

    # Regla para "forzar suma por línea a 2d" en el documento (bucket de líneas)
    def _debe_sumar_linea_2d(self, iva_rate: Decimal, cantidad: Decimal, clave_unidad: str) -> bool:
        """
        True => la línea se suma por total_linea_2d (2d) en el documento.
        Política: solo aplica cuando IVA = 0%, unidad NO es KGM y cantidad es ENTERA.
        """
        if iva_rate != 0:
            return False
        cu = (clave_unidad or '').upper()
        if cu in self.UNIDADES_PESO:
            return False
        return self._decimals_of(cantidad) <= self.MAX_DEC_NO_PESO

    # ------------------------
    # Cálculo por partida
    # ------------------------
    def calcular_valores_partida(self, tipo_impuesto_id: int):
        self._validar_claves_sat(self.clave_sat, self.clave_unidad)

        precio = q6(self._to_decimal(self.precio))
        cantidad = q6(self._to_decimal(self.cantidad))  # entrada “cruda” a 6d
        subtotal = precio * cantidad

        cfg_sat = self._resolver_con_satcfdi(self.clave_sat, self.clave_unidad)
        cfg = self._forzar_por_tax_type(tipo_impuesto_id, cfg_sat or {})

        iva_rate = self._to_decimal(cfg.get('iva_rate') or '0')
        base_iva_incl_ieps = bool(cfg.get('base_iva_incluye_ieps', True))

        ieps_cfg = cfg.get('ieps') or {}
        ieps_total = Decimal('0')
        ieps_es_cuota = False

        if ieps_cfg.get('tipo') == 'porcentaje' and ieps_cfg.get('rate'):
            rate = self._to_decimal(ieps_cfg['rate'])
            ieps_total = subtotal * rate
        elif ieps_cfg.get('tipo') == 'cuota' and ieps_cfg.get('cuota') is not None:
            cuota = self._to_decimal(ieps_cfg['cuota'])
            ieps_total = cuota * cantidad
            ieps_es_cuota = True

        iva_total = Decimal('0')
        if iva_rate > 0:
            base_iva = subtotal + ieps_total if base_iva_incl_ieps else subtotal
            iva_total = base_iva * iva_rate

        # Retenciones (si existieran)
        ret_isr = Decimal('0')
        rets = cfg.get('retenciones') or {}
        if 'isr' in rets and rets['isr']:
            ret_isr = subtotal * self._to_decimal(rets['isr'])

        # Presentación 6d (excepto IEPS cuota, que va crudo)
        cantidad6 = q6(cantidad)
        precio6   = q6(precio)
        subtotal6 = q6(subtotal)
        iva6      = q6(iva_total)
        ret6      = q6(ret_isr)
        ieps_presentacion = ieps_total if ieps_es_cuota else q6(ieps_total)

        impuestos6 = q6(iva6 + (ieps_total if ieps_es_cuota else ieps_presentacion) - ret6)
        total6 = q6(subtotal6 + impuestos6)

        # Datos "raw" para agregación
        subtotal_raw = subtotal
        iva_raw      = iva_total
        ieps_raw     = ieps_total
        ret_raw      = ret_isr

        # Impuestos porcentuales a 2d por línea (para suma por línea)
        iva_line_2d  = q2(iva_total) if (iva_rate > 0 and not ieps_es_cuota) else Decimal('0')
        ieps_pct_2d  = q2(ieps_total) if (not ieps_es_cuota and ieps_total) else Decimal('0')
        ret_line_2d  = q2(ret_isr) if ret_isr else Decimal('0')

        total_linea_2d = q2(subtotal + ieps_total + iva_total - ret_isr)

        # Bucket (regla)
        cu = (self.clave_unidad or '').upper()
        forzar_2d = self._debe_sumar_linea_2d(iva_rate=iva_rate, cantidad=cantidad, clave_unidad=cu)

        return {
            'clave_unidad': self.clave_unidad,
            'clave_sat': self.clave_sat,

            # Presentación partida (6d)
            'cantidad': cantidad6,
            'precio': precio6,
            'subtotal': subtotal6,
            'ieps': ieps_presentacion,
            'ieps_es_cuota': ieps_es_cuota,
            'iva': iva6,
            'retenciones': ret6,
            'impuestos': impuestos6,
            'total': total6,

            # Para agregación (crudo)
            'subtotal_raw': subtotal_raw,
            'iva_raw': iva_raw,
            'ieps_raw': ieps_raw,
            'ret_raw': ret_raw,

            # Impuestos porcentuales por línea a 2d
            'iva_line_2d': iva_line_2d,
            'ieps_pct_line_2d': ieps_pct_2d,
            'ret_line_2d': ret_line_2d,

            'total_linea_2d': total_linea_2d,
            'forzar_2d_en_doc': forzar_2d,
            'TaxTypeID': tipo_impuesto_id,
            'Unit': cu,
        }

    # ------------------------
    # Agregación de documento (existente)
    # ------------------------
    @staticmethod
    def _as_dec(p, key, default='0'):
        v = p.get(key, default)
        return v if isinstance(v, Decimal) else Decimal(str(v))

    @staticmethod
    def _line_total_2d_infer(p) -> Decimal:
        sub_raw = Impuestos._as_dec(p, 'subtotal_raw', p.get('subtotal', '0'))
        ieps_raw = Impuestos._as_dec(p, 'ieps_raw', p.get('ieps', '0'))
        iva_raw  = Impuestos._as_dec(p, 'iva_raw',  p.get('iva', '0'))
        ret_raw  = Impuestos._as_dec(p, 'ret_raw',  p.get('retenciones', '0'))
        ieps_es_cuota = bool(p.get('ieps_es_cuota', False))

        sub_2d = q2(sub_raw)
        if ieps_es_cuota:
            ieps_line = ieps_raw
            iva_line  = iva_raw
        else:
            ieps_line = q2(ieps_raw) if ieps_raw else Decimal('0')
            iva_line  = q2(iva_raw)  if iva_raw  else Decimal('0')
        ret_2d = q2(ret_raw) if ret_raw else Decimal('0')

        return q2(sub_2d + ieps_line + iva_line - ret_2d)

    @staticmethod
    def _es_ieps_cuota_infer(p) -> bool:
        if p.get('ieps_es_cuota', None) is True:
            return True
        tt = p.get('TaxTypeID', None)
        return tt in (18, 19, 20)

    @staticmethod
    def _cantidad_decimales_infer(p) -> int:
        c = p.get('cantidad', None)
        if c is None:
            return 0
        c = c if isinstance(c, Decimal) else Decimal(str(c))
        t = c.as_tuple()
        return 0 if t.exponent >= 0 else -t.exponent

    @staticmethod
    def _clave_unidad_infer(p) -> str:
        cu = p.get('clave_unidad') or p.get('Unit') or ''
        return (str(cu)).upper()

    @staticmethod
    def _iva_rate_is_zero_infer(p) -> bool:
        tt = p.get('TaxTypeID', None)
        if tt == 10:
            return True
        iva = Impuestos._as_dec(p, 'iva_raw', p.get('iva', '0'))
        return iva == Decimal('0')

    @classmethod
    def _debe_sumar_linea_2d_infer(cls, p) -> bool:
        if not cls._iva_rate_is_zero_infer(p):
            return False
        cu = cls._clave_unidad_infer(p)
        if cu in cls.UNIDADES_PESO:
            return False
        return cls._cantidad_decimales_infer(p) <= cls.MAX_DEC_NO_PESO

    @staticmethod
    def _pick_percentual_line2d(p, key_line2d, key_raw, key_pres) -> Decimal:
        if p.get(key_line2d) is not None:
            v = p.get(key_line2d)
            return v if isinstance(v, Decimal) else Decimal(str(v))
        raw = Impuestos._as_dec(p, key_raw, p.get(key_pres, '0'))
        return q2(raw) if raw else Decimal('0')

    @staticmethod
    def doc_totales_por_documento(partidas, sumar_por_lineas: bool = False):
        def es_ieps_cuota(p) -> bool:
            return Impuestos._es_ieps_cuota_infer(p) if hasattr(Impuestos, "_es_ieps_cuota_infer") else p.get('ieps_es_cuota', False)

        if sumar_por_lineas:
            total_lineas = Decimal('0')
            sub_acc = Decimal('0')
            ieps_acc = Decimal('0')
            iva_acc = Decimal('0')
            ret_acc = Decimal('0')

            for p in partidas:
                tl2 = p.get('total_linea_2d')
                if tl2 is None:
                    tl2 = Impuestos._line_total_2d_infer(p)
                elif not isinstance(tl2, Decimal):
                    tl2 = Decimal(str(tl2))
                total_lineas += tl2

                sub_acc += q2(Impuestos._as_dec(p, 'subtotal_raw', p.get('subtotal', '0')))
                if es_ieps_cuota(p):
                    ieps_acc += Impuestos._as_dec(p, 'ieps_raw', p.get('ieps', '0'))
                    iva_acc  += Impuestos._as_dec(p, 'iva_raw',  p.get('iva', '0'))
                else:
                    ieps_acc += Impuestos._pick_percentual_line2d(p, 'ieps_pct_line_2d', 'ieps_raw', 'ieps')
                    iva_acc  += Impuestos._pick_percentual_line2d(p, 'iva_line_2d', 'iva_raw', 'iva')

                ret_acc += Impuestos._pick_percentual_line2d(p, 'ret_line_2d', 'ret_raw', 'retenciones')

            return {
                'subtotal_doc_2d': q2(sub_acc),
                'ieps_doc_2d':     q2(ieps_acc),
                'iva_doc_2d':      q2(iva_acc),
                'ret_doc_2d':      q2(ret_acc),
                'total_doc':       q2(total_lineas),
            }

        # ------- Híbrido (con bucket) -------
        suma_lineas_2d = Decimal('0')
        sub_raw = Decimal('0')
        ieps_cuota_raw = Decimal('0')
        iva_pct_sum_raw = Decimal('0')
        iva_pct_sum_2d  = Decimal('0')
        ieps_pct_sum_2d = Decimal('0')
        ret_sum_2d      = Decimal('0')

        for p in partidas:
            f2d = p.get('forzar_2d_en_doc', None)
            if f2d is None:
                f2d = Impuestos._debe_sumar_linea_2d_infer(p)

            if f2d:
                tl2 = p.get('total_linea_2d')
                if tl2 is None:
                    tl2 = Impuestos._line_total_2d_infer(p)
                elif not isinstance(tl2, Decimal):
                    tl2 = Decimal(str(tl2))
                suma_lineas_2d += tl2
            else:
                sub_raw += Impuestos._as_dec(p, 'subtotal_raw', p.get('subtotal', '0'))

                if es_ieps_cuota(p):
                    ieps_cuota_raw += Impuestos._as_dec(p, 'ieps_raw', p.get('ieps', '0'))
                    iva_pct_sum_raw += Impuestos._as_dec(p, 'iva_raw',  p.get('iva', '0'))
                else:
                    ieps_pct_sum_2d += Impuestos._pick_percentual_line2d(
                        p, 'ieps_pct_line_2d', 'ieps_raw', 'ieps'
                    )
                    iva_pct_sum_2d += Impuestos._pick_percentual_line2d(
                        p, 'iva_line_2d', 'iva_raw', 'iva'
                    )

                ret_sum_2d += Impuestos._pick_percentual_line2d(
                    p, 'ret_line_2d', 'ret_raw', 'retenciones'
                )

        iva_pct_final = q2(iva_pct_sum_raw) + q2(iva_pct_sum_2d)
        total_crudo_restante = sub_raw + ieps_cuota_raw + iva_pct_final + q2(ieps_pct_sum_2d) - q2(ret_sum_2d)
        total_doc = suma_lineas_2d + q2(total_crudo_restante)

        return {
            'subtotal_doc_2d': q2(sub_raw),
            'ieps_doc_2d':     q2(ieps_cuota_raw + ieps_pct_sum_2d),
            'iva_doc_2d':      q2(iva_pct_final),
            'ret_doc_2d':      q2(ret_sum_2d),
            'total_doc':       q2(total_doc),
        }

    # ------------------------
    # Con TRaza (útil para depurar)
    # ------------------------
    @staticmethod
    def doc_totales_con_traza(partidas):
        traza_lineas_2d = []
        traza_crudo = []

        suma_lineas_2d = Decimal('0')
        sub_raw = Decimal('0')
        ieps_cuota_raw = Decimal('0')
        iva_pct_sum_raw = Decimal('0')
        iva_pct_sum_2d  = Decimal('0')
        ieps_pct_sum_2d = Decimal('0')
        ret_sum_2d      = Decimal('0')

        for p in partidas:
            subr = Impuestos._as_dec(p, 'subtotal_raw', p.get('subtotal', '0'))
            iepsr = Impuestos._as_dec(p, 'ieps_raw', p.get('ieps', '0'))
            ivar  = Impuestos._as_dec(p, 'iva_raw',  p.get('iva', '0'))
            retr  = Impuestos._as_dec(p, 'ret_raw',  p.get('retenciones', '0'))

            f2d = p.get('forzar_2d_en_doc', None)
            if f2d is None:
                f2d = Impuestos._debe_sumar_linea_2d_infer(p)

            if f2d:
                tl2 = p.get('total_linea_2d')
                if tl2 is None:
                    tl2 = Impuestos._line_total_2d_infer(p)
                elif not isinstance(tl2, Decimal):
                    tl2 = Decimal(str(tl2))
                suma_lineas_2d += tl2

                traza_lineas_2d.append({
                    'key': p.get('ProductKey'),
                    'docitem': p.get('DocumentItemID', 0),
                    'total_linea_2d': str(tl2),
                })
            else:
                sub_raw += subr

                if Impuestos._es_ieps_cuota_infer(p):
                    ieps_cuota_raw += iepsr
                    iva_pct_sum_raw += ivar
                else:
                    ieps_pct_sum_2d += Impuestos._pick_percentual_line2d(
                        p, 'ieps_pct_line_2d', 'ieps_raw', 'ieps'
                    )
                    iva_pct_sum_2d += Impuestos._pick_percentual_line2d(
                        p, 'iva_line_2d', 'iva_raw', 'iva'
                    )

                ret_sum_2d += Impuestos._pick_percentual_line2d(
                    p, 'ret_line_2d', 'ret_raw', 'retenciones'
                )

                traza_crudo.append({
                    'key': p.get('ProductKey'),
                    'docitem': p.get('DocumentItemID', 0),
                    'sub_raw': str(q6(subr)),
                    'ieps_raw': str(q6(iepsr)),
                    'iva_raw': str(q6(ivar)),
                    'ret_raw': str(q6(retr)),
                })

        iva_pct_final = q2(iva_pct_sum_raw) + q2(iva_pct_sum_2d)
        total_crudo_restante = sub_raw + ieps_cuota_raw + iva_pct_final + q2(ieps_pct_sum_2d) - q2(ret_sum_2d)
        resumen = {
            'subtotal_doc_2d': q2(sub_raw),
            'ieps_doc_2d':     q2(ieps_cuota_raw + ieps_pct_sum_2d),
            'iva_doc_2d':      q2(iva_pct_final),
            'ret_doc_2d':      q2(ret_sum_2d),
            'total_doc':       q2(suma_lineas_2d + q2(total_crudo_restante)),
        }

        return {
            'resumen': resumen,
            'bucket_lineas_2d': traza_lineas_2d,
            'bucket_crudo': traza_crudo,
        }

    # ------------------------
    # NUEVO: Agregación con INFERENCIA automática + snap anti-centavo
    # ------------------------
    @classmethod
    def doc_totales_auto(cls, partidas, snap_umbral: Decimal | float = Decimal('0.01')):
        """
        Elige automáticamente el escenario:
          REGLAS (en orden):
            1) Si hay IEPS CUOTA -> 'hibrido'
            2) Si 100% de líneas son KGM y (TaxTypeID==10 o IVA=0%) -> 'por_lineas'
            3) Si mezcla KGM + H87 y existe alguna línea con IVA>0 -> 'por_lineas'
            4) Si TODAS las líneas tienen IVA=0 -> 'por_lineas'
            5) En cualquier otro caso -> 'hibrido'
          Además: SNAP anti-centavo -> si |híbrido - por_lineas| ≤ umbral, usa 'por_lineas'.
        """
        total_lineas = max(len(partidas), 1)
        kgm_count = 0
        h87_count = 0
        hay_ieps_cuota = False
        hay_iva_pos = False
        todas_iva_cero = True

        for p in partidas:
            cu = (p.get('clave_unidad') or p.get('Unit') or '').upper()
            if cu in cls.UNIDADES_PESO:
                kgm_count += 1
            if cu in cls.UNIDADES_PIEZA:
                h87_count += 1

            if cls._es_ieps_cuota_infer(p):
                hay_ieps_cuota = True

            iva_raw = cls._as_dec(p, 'iva_raw', p.get('iva', '0'))
            if iva_raw != 0:
                hay_iva_pos = True
                todas_iva_cero = False

        # Calcula ambos escenarios
        res_h = cls.doc_totales_por_documento(partidas, sumar_por_lineas=False)
        res_l = cls.doc_totales_por_documento(partidas, sumar_por_lineas=True)

        # Reglas de selección
        if hay_ieps_cuota:
            elegido = 'hibrido'
            motivo = 'IEPS CUOTA detectado'
            resumen = res_h
        elif kgm_count == total_lineas and not hay_iva_pos:
            elegido = 'por_lineas'
            motivo = '100% KGM con IVA=0 (perfil báscula)'
            resumen = res_l
        elif (kgm_count > 0 and h87_count > 0 and hay_iva_pos):
            elegido = 'por_lineas'
            motivo = 'Mezcla KGM+H87 con IVA>0 (ERP suele sumar por línea)'
            resumen = res_l
        elif todas_iva_cero:
            elegido = 'por_lineas'
            motivo = 'Todas las líneas con IVA=0'
            resumen = res_l
        else:
            elegido = 'hibrido'
            motivo = 'Perfil mixto sin IEPS CUOTA predominante'
            resumen = res_h

        # SNAP anti-centavo (si casi empatan, preferimos por_lineas como hace el ERP)
        try:
            delta = abs(res_h['total_doc'] - res_l['total_doc'])
        except Exception:
            delta = Decimal('0')

        umbral = Decimal(str(snap_umbral))
        if delta <= umbral:
            elegido = 'por_lineas'
            motivo = f'SNAP anti-centavo (|híbrido - líneas| ≤ {umbral})'
            resumen = res_l

        return {
            'escenario_elegido': elegido,
            'motivo': motivo,
            'resumen': resumen,
            'alternativo': {
                'hibrido': res_h,
                'por_lineas': res_l
            }
        }