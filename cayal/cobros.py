from decimal import Decimal, ROUND_HALF_UP
from .datos import BaseDatos

class Cobros(BaseDatos):

    def __init__(
        self,
        cadena_de_conexion: str = None,
        base_de_datos: str = None,
        usar_localdb: bool = False,
        localdb_instance: str = r"(localdb)\MSSQLLocalDB",
        servidor: str = None,  # override de servidor sin romper defaults
    ):
        super().__init__(
            cadena_de_conexion=cadena_de_conexion,
            base_de_datos=base_de_datos,
            localdb_instance=localdb_instance,
            usar_localdb=usar_localdb,
            servidor=servidor,
        )

        self._document_id = None
        self._financial_operation_id = None
        self._payment_method_id = None
        self._amount = None
        self._financial_entity_id = None
        self._business_entity_id = None
        self._official_number = None
        self._official_name = None
        self._afiliacion = None
        self._created_by = None
        self._date_operation = None
        self._total = None
        self._total_paid = None
        self._modality = None
        self._total_amount = None
        self._barcode = None
        self._vendor_user_id = 0

    @property
    def vendor_user_id(self):
        return self._vendor_user_id

    @vendor_user_id.setter
    def vendor_user_id(self, value):
        self._vendor_user_id = value

    @property
    def barcode(self):
        return self._barcode
    
    @barcode.setter
    def barcode(self, value):
        self._barcode = value

    @property
    def modality(self):
        return self._modality
    
    @modality.setter
    def modality(self, value):
        self._modality = value

    @property
    def total(self):
        return self._total
    
    @total.setter
    def total(self, value):
        self._total = value

    @property
    def total_paid(self):
        return self._total_paid
    
    @total_paid.setter
    def total_paid(self, value):
        self._total_paid = value

    @property
    def business_entity_id(self):
        return self._business_entity_id
    
    @business_entity_id.setter
    def business_entity_id(self, value):
        self._business_entity_id = value
    
    @property
    def official_number(self):
        return self._official_number
    
    @official_number.setter
    def official_number(self, value):
        self._official_number = value
    
    @property
    def official_name(self):
        return self._official_name
    
    @official_name.setter
    def official_name(self, value):
        self._official_name = value
    
    @property
    def afiliacion(self):
        return self._afiliacion
    
    @afiliacion.setter
    def afiliacion(self, value):
        self._afiliacion = value
    
    @property
    def created_by(self):
        return self._created_by
    
    @created_by.setter
    def created_by(self, value):
        self._created_by = value

    @property
    def document_id(self):
        return self._document_id
    
    @document_id.setter
    def document_id(self, value):
        self._document_id = value

    @property
    def financial_operation_id(self):
        return self._financial_operation_id
    
    @financial_operation_id.setter
    def financial_operation_id(self, value):
        self._financial_operation_id = value

    @property
    def payment_method_id(self):
        return self._payment_method_id
    
    @payment_method_id.setter
    def payment_method_id(self, value):
        self._payment_method_id = value

    @property
    def amount(self):
        return self._amount
    
    @amount.setter
    def amount(self, value):
        self._amount = value
    
    @property
    def financial_entity_id(self):
        return self._financial_entity_id
    
    @financial_entity_id.setter
    def financial_entity_id(self, value):
        self._financial_entity_id = value

    @property
    def date_operation(self):
        return self._date_operation
    
    @date_operation.setter
    def date_operation(self, value):
        self._date_operation = value

    @property
    def total_amount(self):
        return self._total_amount
    
    @total_amount.setter
    def total_amount(self, value):
        self._total_amount = value

    def _validate_parameters_transaction(self):
        properties = [
            self._document_id, self._payment_method_id, self._total_paid, self._total, self._total_amount, self._barcode,
            self._amount, self._financial_entity_id, self._business_entity_id, self._modality,
            self._official_number, self._official_name, self._afiliacion, self._created_by, self._date_operation
        ]
        return all(prop is not None for prop in properties)

    def create_payment(self):
        if not self._validate_parameters_transaction():
            print('falta asignar valores a algunas variables de clase.')
            return
        
        # modalidad 1 es 1 cobro por cada documento a saldar
        if self._modality == 1:
            self._total_amount = self._amount

        if not self._financial_operation_id or self._modality == 1:
            self._insert_doc_financial_operation()

        self._insert_document_payment()
        self._update_status_paid_id()

        if self._payment_method_id in (28, 4):
            self._update_card_payment(self._payment_method_id)

    def _insert_document_payment(self):
        params_integration = (self._document_id,
                              self._date_operation,
                              self._amount,
                              self._financial_operation_id)
        
        self.command("""
            DECLARE @DocumentID INT = ?
            DECLARE @DateOperation DATETIME2 = ?
            DECLARE @Amount FLOAT = ?
            DECLARE @FinancialOperationID BIGINT = ?
            DECLARE @PartialityNumber INT

            SET @PartialityNumber = ( SELECT COUNT(DocumentPaymentID) 
                                    FROM docDocumentPayment
                                    WHERE DocumentID = @DocumentID 
                                        AND DeletedOn IS NULL)

            INSERT INTO docDocumentPayment (DocumentID, FinancialOperationID, DateOperation, Amount, Rate, AmountPaidCurrency, PartialityNumber)
                    VALUES (@DocumentID, @FinancialOperationID, @DateOperation, @Amount, 1, @Amount, @PartialityNumber+1)
            """, (params_integration))

    def _insert_doc_financial_operation(self):

        params_payment = (self._payment_method_id,
                          self._business_entity_id,
                          self._total_amount,
                          self._date_operation,
                          self._official_number,
                          self._official_name,
                          self._financial_entity_id,
                          self._afiliacion,
                          self._barcode,
                          self._created_by,
                          self._vendor_user_id)


        financial_operation_id = self.command("""
                             
            DECLARE @PaymentMethodID INT = ?
            DECLARE @BusinessEntityID INT = ?
            DECLARE @Amount FLOAT = ?
            DECLARE @DateOperation DATETIME2 = ?
            DECLARE @OfficialNumber NVARCHAR(20) = ?
            DECLARE @OfficialName NVARCHAR(255) = ?
            DECLARE @BancoID INT = ?
            DECLARE @Afiliacion NVARCHAR(125) = ?                             
            DECLARE @Barcode NVARCHAR(13) = ?        
            DECLARE @CreatedBy INT = ?
            DECLARE @VendorUserID INT = ?                                              
                        
            -- Obtiene nombres de usuario
            DECLARE @VendorName NVARCHAR(100);
            DECLARE @CreatedByName NVARCHAR(100);

            -- Nombre del vendedor si existe
            SELECT @VendorName = UserName
            FROM engUser
            WHERE UserID = NULLIF(@VendorUserID, 0);

            -- Nombre de quien creó el registro
            SELECT @CreatedByName = UserName
            FROM engUser
            WHERE UserID = @CreatedBy;

            -- Texto base según forma de pago
            DECLARE @BaseTexto NVARCHAR(50);

            SET @BaseTexto =
                CASE
                    WHEN @PaymentMethodID = 1  THEN N'Cobrado en Efectivo por '
                    WHEN @PaymentMethodID = 2  THEN N'Cobrado en Cheque por '
                    WHEN @PaymentMethodID = 3  THEN N'Cobrado en Transferencia por '
                    WHEN @PaymentMethodID = 4  THEN N'Cobrado en TCredito por '
                    WHEN @PaymentMethodID = 28 THEN N'Cobrado en TDebito por '
                    ELSE N'Cobro por '
                END;

            -- Construcción del texto final
            DECLARE @TextoCobro NVARCHAR(200);

            IF @VendorUserID IS NOT NULL AND @VendorUserID <> 0
            BEGIN
                SET @TextoCobro = @BaseTexto + ISNULL(@VendorName, N'(Sin Vendedor)')
                                + N' saldado por ' + ISNULL(@CreatedByName, N'(Sin Usuario)');
            END
            ELSE
            BEGIN
                SET @TextoCobro = @BaseTexto + ISNULL(@CreatedByName, N'(Sin Usuario)');
            END;
                                                               
            INSERT INTO docFinancialOperation (ModuleID, DocumentTypeID, DocRecipientID, OwnedBusinessEntityID, BusinessEntityID, CurrencyID,
                                                Rate, FinancialEntityID, PaymentMethodID, AmountRate, Amount, FinancialEntityAmount, Description,
                                                CreatedOn, CreatedBy, DateOperation, DateAffectation, DebitCreditCoef, TotalLetter, RFC, RecipientName,
                                                BancoID, Afiliacion, Barcode, VendorUserID)
                      VALUES (248, 31, 1, 1, @BusinessEntityID, 3, 1, 2, @PaymentMethodID, @Amount, @Amount, @Amount, @TextoCobro, GETDATE(),
                                @CreatedBy, @DateOperation, @DateOperation, 1, dbo.FNCANTIDADCONLETRA(@Amount), @OfficialNumber, @OfficialName,
                                @BancoID, @Afiliacion, @Barcode, @VendorUserID)

        """, (params_payment))

        self._financial_operation_id = financial_operation_id

    def _update_status_paid_id(self):
        # 1) Trae la suma de pagos como float o int
        total_paid_raw = self.fetchone(
            "SELECT ISNULL(SUM(Amount),0) FROM docDocumentPayment WHERE DocumentID = ? AND DeletedOn IS NULL",
            (self._document_id,)
        ) or 0

        # 2) Convierte ambos a Decimal
        total = Decimal(str(self._total))
        total_paid = Decimal(str(total_paid_raw))

        # 3) Calcula balance y lo redondea a 2 decimales
        balance = (total - total_paid).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        # 4) Decide el status_paid_id
        if balance == total:
            status_paid_id = 3
        elif balance == 0:
            status_paid_id = 1
        elif balance > 0:
            status_paid_id = 2
        else:  # balance < 0
            status_paid_id = 4

        # 5) Guarda en la BD
        self.command(
            "UPDATE docDocument SET Balance = ?, StatusPaidID = ?, TotalPaid = ? WHERE DocumentID = ?",
            (balance, status_paid_id, total_paid, self._document_id)
        )
    def _update_card_payment(self, payment_method_id = 1):
        self.command('UPDATE docDocument SET CobroTarjeta = ? WHERE DocumentID = ?',
                     (payment_method_id, self._document_id, ))
