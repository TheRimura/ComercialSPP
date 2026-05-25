import datetime

class Documento:
    def __init__(self):
        self._document_id = 0
        self._order_document_id = 0
        self._prefix = ''
        self._foio = ''
        self._business_entity_id = 0
        self._module_id = 0
        self._created_by = 0
        self._depot_id = 0
        self._total = 0
        self._total_paid = 0
        self._balance = 0
        self._subtotal = 0
        self._total_tax = 0
        self._status_paid_id = 0
        self._doc_type = ''
        self._cfd_type_id = 0
        self._cfd_status_id = 0
        self._docfolio = ''
        self._created_on = None
        self._cancelled_on = None
        self._comments = None
        self._depot_name = None
        self._official_name = None
        self._business_entity_depot_id = 0
        self._items = []
        self._items_extra = []
        self._consulta = {}
        self._address_details = {}
        self._address_detail_id = 0
        self._address_name = 'Direción Fiscal'
        self._payments_applied = 0 
        self._customer_type_id = 2
        self._order_parameters = {}
        self._delivery_cost = 20
        self._changes_log = []
        
        self._destination_document_id = 0
        self._source_document_id = 0
        self._adicional_document_id = 0
        self._finish_document = 0
        self._ieps = 0
        self._iva = 0
        self._amount_received = 0
        self._customer_change = 0

        self._forma_pago = ''
        self._metodo_pago = ''
        self._receptor_uso_cfdi = ''
        self._credit_exceeded_amount = 0
        self._credit_document_available = 0

    @property
    def credit_exceeded_amount(self):
        return self._credit_exceeded_amount

    @credit_exceeded_amount.setter
    def credit_exceeded_amount(self, value):
        self._credit_exceeded_amount = value

    @property
    def credit_document_available(self):
        return self._credit_document_available

    @credit_document_available.setter
    def credit_document_available(self, value):
        self._credit_document_available = value
        
    @property
    def forma_pago(self):
        return self._forma_pago

    @forma_pago.setter
    def forma_pago(self, value):
        self._forma_pago = value

    @property
    def metodo_pago(self):
        return self._metodo_pago

    @metodo_pago.setter
    def metodo_pago(self, value):
        self._metodo_pago = value

    @property
    def receptor_uso_cfdi(self):
        return self._receptor_uso_cfdi

    @receptor_uso_cfdi.setter
    def receptor_uso_cfdi(self, value):
        self._receptor_uso_cfdi = value

    @property
    def amount_received(self):
        return self._amount_received

    @amount_received.setter
    def amount_received(self, value):
        self._amount_received = value


    @property
    def customer_change(self):
        return self._customer_change

    @customer_change.setter
    def customer_change(self, value):
        self._customer_change = value

    @property
    def ieps(self):
        return self._ieps

    @ieps.setter
    def ieps(self, value):
        self._ieps = value


    @property
    def iva(self):
        return self._iva

    @iva.setter
    def iva(self, value):
        self._iva = value

    @property
    def folio(self):
        return self._folio

    @folio.setter
    def folio(self, value):
        self._folio = value

    @property
    def adicional_document_id(self):
        return self._adicional_document_id

    @adicional_document_id.setter
    def adicional_document_id(self, value):
        self._adicional_document_id = value

    @property
    def finish_document(self):
        return self._finish_document

    @finish_document.setter
    def finish_document(self, value):
        self._finish_document = value

    @property
    def destination_document_id(self):
        return self._destination_document_id

    @destination_document_id.setter
    def destination_document_id(self, value):
        self._destination_document_id = value

    @property
    def source_document_id(self):
        return self._source_document_id

    @source_document_id.setter
    def source_document_id(self, value):
        self._source_document_id = value

    @property
    def changes_log(self):
        return self._changes_log
    
    @changes_log.setter
    def changes_log(self, value):
        self._changes_log = value

    @property
    def items_extra(self):
        return self._items_extra
    
    @items_extra.setter
    def items_extra(self, value):
        self._items_extra = value

    @property
    def delivery_cost(self):
        return self._delivery_cost
    
    @delivery_cost.setter
    def delivery_cost(self, value):
        self._delivery_cost = value

    @property
    def order_parameters(self):
        return self._order_parameters
    
    @order_parameters.setter
    def order_parameters(self, value):
        self._order_parameters = value

    @property
    def customer_type_id(self):
        return self._customer_type_id

    @customer_type_id.setter
    def customer_type_id(self, value):
        self._customer_type_id = value

     # Getter y setter para cfd_type_id
    @property
    def cfd_type_id(self):
        return self._cfd_type_id

    @cfd_type_id.setter
    def cfd_type_id(self, value):
        self._cfd_type_id = value

    # Getter y setter para address_details
    @property
    def address_details(self):
        return self._address_details

    @address_details.setter
    def address_details(self, value):
        self._address_details = value

    # Getter y setter para address_detail_id
    @property
    def address_detail_id(self):
        return self._address_detail_id

    @address_detail_id.setter
    def address_detail_id(self, value):
        self._address_detail_id = value

    # Getter y setter para address_name
    @property
    def address_name(self):
        return self._address_name

    @address_name.setter
    def address_name(self, value):
        self._address_name = value

    # Getter y setter para consulta
    @property
    def consulta(self):
        return self._consulta

    @consulta.setter
    def consulta(self, nueva_consulta):
        self._consulta = nueva_consulta[0]

    # Getter y setter para items
    @property
    def items(self):
        return self._items

    @items.setter
    def items(self, value):
        self._items = value

    # Getter y setter para payments_applied
    @property
    def payments_applied(self):
        return self._payments_applied

    @payments_applied.setter
    def payments_applied(self, value):
        self._payments_applied = value

    # Getter y setter para business_entity_depot_id
    @property
    def business_entity_depot_id(self):
        return self._business_entity_depot_id

    @business_entity_depot_id.setter
    def business_entity_depot_id(self, value):
        self._business_entity_depot_id = value

    # Getter y setter para official_name
    @property
    def official_name(self):
        return self._official_name

    @official_name.setter
    def official_name(self, value):
        self._official_name = value

    # Getter y setter para depot_name
    @property
    def depot_name(self):
        return self._depot_name

    @depot_name.setter
    def depot_name(self, value):
        self._depot_name = value

    # Getter y setter para comments
    @property
    def comments(self):
        return self._comments

    @comments.setter
    def comments(self, value):
        self._comments = value

    # Getter y setter para document_id
    @property
    def document_id(self):
        return self._document_id

    @document_id.setter
    def document_id(self, value):
        self._document_id = value

    @property
    def order_document_id(self):
        return self._order_document_id

    @order_document_id.setter
    def order_document_id(self, value):
        self._order_document_id = value

    # Getter y setter para prefix
    @property
    def prefix(self):
        return self._prefix

    @prefix.setter
    def prefix(self, value):
        self._prefix = value

    # Getter y setter para business_entity_id
    @property
    def business_entity_id(self):
        return self._business_entity_id

    @business_entity_id.setter
    def business_entity_id(self, value):
        self._business_entity_id = value

    # Getter y setter para module_id
    @property
    def module_id(self):
        return self._module_id

    @module_id.setter
    def module_id(self, value):
        self._module_id = value

    # Getter y setter para created_by
    @property
    def created_by(self):
        return self._created_by

    @created_by.setter
    def created_by(self, value):
        self._created_by = value

    # Getter y setter para depot_id
    @property
    def depot_id(self):
        return self._depot_id

    @depot_id.setter
    def depot_id(self, value):
        self._depot_id = value

    # Getter y setter para subtotal
    @property
    def subtotal(self):
        return self._subtotal

    @subtotal.setter
    def subtotal(self, value):
        self._subtotal = value

    # Getter y setter para total
    @property
    def total(self):
        return self._total

    @total.setter
    def total(self, value):
        self._total = value

    # Getter y setter para total_paid
    @property
    def total_paid(self):
        return self._total_paid

    @total_paid.setter
    def total_paid(self, value):
        self._total_paid = value

    # Getter y setter para balance
    @property
    def balance(self):
        return self._balance

    @balance.setter
    def balance(self, value):
        self._balance = value

    # Getter y setter para total_tax
    @property
    def total_tax(self):
        return self._total_tax

    @total_tax.setter
    def total_tax(self, value):
        self._total_tax = value

    # Getter y setter para status_paid_id
    @property
    def status_paid_id(self):
        return self._status_paid_id

    @status_paid_id.setter
    def status_paid_id(self, value):
        self._status_paid_id = value

    # Getter y setter para doc_type
    @property
    def doc_type(self):
        return self._doc_type

    @doc_type.setter
    def doc_type(self, value):
        self._doc_type = value

    # Getter y setter para cfd_status_id
    @property
    def cfd_status_id(self):
        return self._cfd_status_id

    @cfd_status_id.setter
    def cfd_status_id(self, value):
        self._cfd_status_id = value

    # Getter y setter para docfolio
    @property
    def docfolio(self):
        return self._docfolio

    @docfolio.setter
    def docfolio(self, value):
        self._docfolio = value

    # Getter y setter para created_on
    @property
    def created_on(self):
        return self._created_on

    @created_on.setter
    def created_on(self, value):
        if isinstance(value, str):
            self._created_on = datetime.datetime.strptime(value, '%Y-%m-%d').date()
        elif isinstance(value, datetime.date):
            self._created_on = value

    # Getter y setter para cancelled_on
    @property
    def cancelled_on(self):
        return self._cancelled_on

    @cancelled_on.setter
    def cancelled_on(self, value):
        if value is None:
            self._cancelled_on = None
        elif isinstance(value, str):
            self._cancelled_on = datetime.datetime.strptime(value, '%Y-%m-%d').date()
        elif isinstance(value, datetime.date):
            self._cancelled_on = value

    def settear_valores_consulta(self):
        if self.consulta:
            consulta = self.consulta

            self.business_entity_id = self.consulta['BusinessEntityID']
            self.document_id = self.consulta['DocumentID']
            self.balance = 0
            self.total_tax = 0
            self.ieps = 0
            self.iva = 0
            self.status_paid_id = 0
            self.doc_type = ''
            self.cfd_status_id = 0
            self.docfolio = ''
            self.folio = ''
            self.created_on = None
            self.cancelled_on = None
            self.comments = None
            self.depot_name = None
            self.official_name = None
            self.business_entity_depot_id = 0
            self.amount_received = 0
            self.customer_change = 0
            self.forma_pago = ''
            self.metodo_pago = ''
            self.receptor_uso_cfdi = ''    

    def reinicializar_atributos(self):
        """Reinicia todos los atributos del Documento a sus valores por defecto."""
        
        self._document_id = 0
        self._prefix = ''
        self._foio = ''
        self._business_entity_id = 0
        self._module_id = 0
        self._created_by = 0
        self._depot_id = 0
        self._total = 0
        self._total_paid = 0
        self._balance = 0
        self._subtotal = 0
        self._total_tax = 0
        self._status_paid_id = 0
        self._doc_type = ''
        self._cfd_type_id = 0
        self._cfd_status_id = 0
        self._docfolio = ''
        self._created_on = None
        self._cancelled_on = None
        self._comments = None
        self._depot_name = None
        self._official_name = None
        self._business_entity_depot_id = 0
        self._items = []
        self._items_extra = []
        self._consulta = {}
        self._address_details = {}
        self._address_detail_id = 0
        self._address_name = ''
        self._payments_applied = 0
        self._customer_type_id = 2
        self._order_parameters = {}
        self._delivery_cost = 20
        self._changes_log = []

        self._destination_document_id = 0
        self._source_document_id = 0
        self._adicional_document_id = 0
        self._finish_document = 0
        self._ieps = 0
        self._iva = 0
        self._amount_received = 0
        self._customer_change = 0

        self._forma_pago = ''
        self._metodo_pago = ''
        self._receptor_uso_cfdi = ''
        self._credit_exceeded_amount = 0
        self._credit_document_available = 0
        self._order_document_id = 0