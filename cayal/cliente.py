class Cliente:
    def __init__(self):
        
        #consulta del cliente desde la bd
        self._consulta = {}

        # informacion basica
        self._business_entity_id = 0
        self._customer_id = 0
        self._official_name = ''
        self._customer_type_id = 0
        self._customer_type_name = ''
        self._zone_id = 0
        self._zone_name = ''
        self._commercial_name = ''
        self._depots = 0

        # informacion de tipo de cliente
        self._cayal_customer_type_id = 0  # cliente empleado, con credito, sin credito
        self._customer_category = ''  # tipo de entrega empleado, servicio a domicilio, carniceria etc
        self._delivery_type_id = 0  # id del tipo de entrega
        self._category_type_id = 0  # parte de la definicion si es persona fisica o moral
        self._business_entity_type_id = 0  # parte de la definicion si es persona fisica o moral

        # informacion fiscal
        self._official_number = ''
        self._official_number_backup = ''
        self._cif = ''
        self._forma_pago = ''
        self._metodo_pago = ''
        self._receptor_uso_cfdi = ''
        self._company_type_name = ''
        self._company_type_names = []

        # informacion de direccion
        self._addresses = 0
        self._deleted_addresses = []
        self._addresses_details = []
        self._addresses_details_backup = []
        self._fiscal_detail_backup = []
        self._address_fiscal_detail_id = 0
        self._address_fiscal_city = ''
        self._address_fiscal_zip_code = 0
        self._address_fiscal_municipality = ''
        self._address_fiscal_state_province = ''
        self._address_fiscal_street = ''
        self._address_fiscal_ext_number = ''
        self._address_fiscal_comments = ''

        self._country_code = ''
        self._state_code = ''
        self._city_code = ''
        self._municipality_code = ''

        # informacion de contacto
        self._phone = ''
        self._cellphone = ''
        self._email = ''

        # informacion crediticia
        self._reference = ''
        self._debt = 0
        self._remaining_credit = 0
        self._authorized_credit = 0
        self._store_credit = 0
        self._oldest_purchase_folio = ''
        self._oldest_purchase_days = 0
        self._credit_block = 0
        self._payment_term_name = ''
        self._payment_term_id = 0
        self._credit_comments = ''
        self._selected_address = 0
        self._documents_with_balance = 0
        self._delivery_cost = 20
        self._coupons_mount = 0
        self._remaining_coupons = 0
        self._coupons_mount_debt = 0
        self._coupons_block = 0
        self._coupons = 0

        self._additional_address_instances = []

    def reinicializar_atributos(self):
        # Consulta del cliente desde la BD
        self._consulta = {}

        # Información básica
        self._business_entity_id = 0
        self._customer_id = 0
        self._official_name = ''
        self._customer_type_id = 0
        self._customer_type_name = ''
        self._zone_id = 0
        self._zone_name = ''
        self._commercial_name = ''
        self._depots = 0

        # Información de tipo de cliente
        self._cayal_customer_type_id = 0
        self._customer_category = ''
        self._delivery_type_id = 0
        self._category_type_id = 0
        self._business_entity_type_id = 0

        # Información fiscal
        self._official_number = ''
        self._official_number_backup = ''
        self._cif = ''
        self._forma_pago = ''
        self._metodo_pago = ''
        self._receptor_uso_cfdi = ''
        self._company_type_name = ''

        # Información de dirección
        self._addresses = 0
        self._address_fiscal_detail_id = 0
        self._address_fiscal_city = ''
        self._address_fiscal_zip_code = 0
        self._address_fiscal_municipality = ''
        self._address_fiscal_state_province = ''
        self._address_fiscal_street = ''
        self._address_fiscal_ext_number = ''
        self._address_fiscal_comments = ''

        self._country_code = ''
        self._state_code = ''
        self._city_code = ''
        self._municipality_code = ''

        # Información de contacto
        self._phone = ''
        self._cellphone = ''
        self._email = ''

        # Información crediticia
        self._reference = ''
        self._debt = 0
        self._remaining_credit = 0
        self._authorized_credit = 0
        self._store_credit = 0
        self._oldest_purchase_folio = ''
        self._oldest_purchase_days = 0
        self._credit_block = 0
        self._payment_term_name = ''
        self._payment_term_id = 0
        self._credit_comments = ''
        self._selected_address = 0
        self._documents_with_balance = 0
        self._delivery_cost = 20
        self._coupons_mount = 0
        self._remaining_coupons = 0
        self._coupons_mount_debt = 0
        self._coupons_block = 0
        self._coupons = 0

    @property
    def deleted_addresses(self):
        return self._deleted_addresses

    @deleted_addresses.setter
    def deleted_addresses(self, value):
        # opcional: validar que sea lista
        if not isinstance(value, list):
            raise ValueError("deleted_addresses debe ser una lista")
        self._deleted_addresses = value

    @property
    def addresses_details_backup(self):
        return self._addresses_details_backup

    @addresses_details_backup.setter
    def addresses_details_backup(self, value):
        # opcional: validar que sea lista
        if not isinstance(value, list):
            raise ValueError("addresses_details debe ser una lista")
        self._addresses_details_backup = value

    @property
    def fiscal_detail_backup(self):
        return self._fiscal_detail_backup

    @addresses_details_backup.setter
    def fiscal_detail_backup(self, value):
        # opcional: validar que sea lista
        if not isinstance(value, list):
            raise ValueError("addresses_details debe ser una lista")
        self._fiscal_detail_backup = value

    @property
    def addresses_details(self):
        return self._addresses_details

    @addresses_details.setter
    def addresses_details(self, value):
        # opcional: validar que sea lista
        if not isinstance(value, list):
            raise ValueError("addresses_details debe ser una lista")
        self._addresses_details = value

    @property
    def coupons(self):
        return self._coupons
    
    @coupons.setter
    def coupons(self, value):
        self._coupons = value

    @property
    def coupons_block(self):
        return self._coupons_block
    
    @coupons_block.setter
    def coupons_block(self, value):
        self._coupons_block = value

    @property
    def coupons_mount(self):
        return self._coupons_mount
    
    @coupons_mount.setter
    def coupons_mount(self, value):
        self._coupons_mount = value

    @property
    def coupons_mount_debt(self):
        return self._coupons_mount_debt

    @coupons_mount_debt.setter
    def coupons_mount_debt(self, value):
        self._coupons_mount_debt = value

    @property
    def remaining_coupons(self):
        # se puede calcular automáticamente
        return self._coupons_mount - self._coupons_mount_debt

    @remaining_coupons.setter
    def remaining_coupons(self, value):
        self._remaining_coupons = value

    @property
    def delivery_cost(self):
        return self._delivery_cost
    
    @delivery_cost.setter
    def delivery_cost(self, value):
        self._delivery_cost = value

    @property
    def documents_with_balance(self):
        return self._documents_with_balance
    
    @documents_with_balance.setter
    def documents_with_balance(self, value):
        self._documents_with_balance = value

    @property
    def selected_address(self):
        return self._selected_address
    
    @selected_address.setter
    def selected_address(self, value):
        self._selected_address = value

    @property
    def depots(self):
        return self._depots
    
    @depots.setter
    def depots(self, value):
        self._depots = value

    @property
    def addresses(self):
        return self._addresses
    
    @addresses.setter
    def addresses(self, value):
        self._addresses = value

    @property
    def payment_term_id(self):
        return self._payment_term_id

    @payment_term_id.setter
    def payment_term_id(self, value):
        self._payment_term_id = value

    @property
    def consulta(self):
        return self._consulta

    @consulta.setter
    def consulta(self, nueva_consulta):
        if isinstance(nueva_consulta, dict):
            self._consulta = nueva_consulta
        
        if isinstance(nueva_consulta, list):
            self._consulta = nueva_consulta[0]

    @property
    def customer_type_name(self):
        return self._customer_type_name

    @customer_type_name.setter
    def customer_type_name(self, value):
        self._customer_type_name = value

    @property
    def credit_comments(self):
        return self._credit_comments

    @credit_comments.setter
    def credit_comments(self, value):
        self._credit_comments = value

    @property
    def business_entity_type_id(self):
        return self._business_entity_type_id

    @business_entity_type_id.setter
    def business_entity_type_id(self, value):
        self._business_entity_type_id = value

    @property
    def category_type_id(self):
        return self._category_type_id

    @category_type_id.setter
    def category_type_id(self, value):
        self._category_type_id = value

    @property
    def country_code(self):
        return self._country_code

    @country_code.setter
    def country_code(self, value):
        self._country_code = value

    @property
    def state_code(self):
        return self._state_code

    @state_code.setter
    def state_code(self, value):
        self._state_code = value

    @property
    def city_code(self):
        return self._city_code

    @city_code.setter
    def city_code(self, value):
        self._city_code = value

    @property
    def municipality_code(self):
        return self._municipality_code

    @municipality_code.setter
    def municipality_code(self, value):
        self._municipality_code = value

    @property
    def business_entity_id(self):
        return self._business_entity_id

    @business_entity_id.setter
    def business_entity_id(self, value):
        self._business_entity_id = value

    @property
    def customer_id(self):
        return self._customer_id

    @customer_id.setter
    def customer_id(self, value):
        self._customer_id = value

    @property
    def official_name(self):
        return self._official_name

    @official_name.setter
    def official_name(self, value):
        self._official_name = value

    @property
    def customer_type_id(self):
        return self._customer_type_id

    @customer_type_id.setter
    def customer_type_id(self, value):
        self._customer_type_id = value

    @property
    def zone_id(self):
        return self._zone_id

    @zone_id.setter
    def zone_id(self, value):
        self._zone_id = value

    @property
    def zone_name(self):
        return self._zone_name

    @zone_name.setter
    def zone_name(self, value):
        self._zone_name = value

    @property
    def commercial_name(self):
        return self._commercial_name

    @commercial_name.setter
    def commercial_name(self, value):
        self._commercial_name = value

    @property
    def cayal_customer_type_id(self):
        return self._cayal_customer_type_id

    @cayal_customer_type_id.setter
    def cayal_customer_type_id(self, value):
        self._cayal_customer_type_id = value

    @property
    def customer_category(self):
        return self._customer_category

    @customer_category.setter
    def customer_category(self, value):
        self._customer_category = value

    @property
    def delivery_type_id(self):
        return self._delivery_type_id

    @delivery_type_id.setter
    def delivery_type_id(self, value):
        self._delivery_type_id = value

    @property
    def official_number(self):
        return self._official_number

    @official_number.setter
    def official_number(self, value):
        self._official_number = value

    @property
    def official_number_backup(self):
        return self._official_number_backup

    @official_number_backup.setter
    def official_number_backup(self, value):
        self._official_number_backup = value

    @property
    def cif(self):
        return self._cif

    @cif.setter
    def cif(self, value):
        self._cif = value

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
    def company_type_name(self):
        return self._company_type_name

    @company_type_name.setter
    def company_type_name(self, value):
        self._company_type_name = value

    @property
    def company_type_names(self):
        return self._company_type_names

    @company_type_names.setter
    def company_type_names(self, value):
        self._company_type_names = value

    @property
    def address_fiscal_detail_id(self):
        return self._address_fiscal_detail_id

    @address_fiscal_detail_id.setter
    def address_fiscal_detail_id(self, value):
        self._address_fiscal_detail_id = value

    @property
    def address_fiscal_city(self):
        return self._address_fiscal_city

    @address_fiscal_city.setter
    def address_fiscal_city(self, value):
        self._address_fiscal_city = value

    @property
    def address_fiscal_zip_code(self):
        return self._address_fiscal_zip_code

    @address_fiscal_zip_code.setter
    def address_fiscal_zip_code(self, value):
        self._address_fiscal_zip_code = value

    @property
    def address_fiscal_municipality(self):
        return self._address_fiscal_municipality

    @address_fiscal_municipality.setter
    def address_fiscal_municipality(self, value):
        self._address_fiscal_municipality = value

    @property
    def address_fiscal_state_province(self):
        return self._address_fiscal_state_province

    @address_fiscal_state_province.setter
    def address_fiscal_state_province(self, value):
        self._address_fiscal_state_province = value

    @property
    def address_fiscal_street(self):
        return self._address_fiscal_street

    @address_fiscal_street.setter
    def address_fiscal_street(self, value):
        self._address_fiscal_street = value

    @property
    def address_fiscal_ext_number(self):
        return self._address_fiscal_ext_number

    @address_fiscal_ext_number.setter
    def address_fiscal_ext_number(self, value):
        self._address_fiscal_ext_number = value

    @property
    def address_fiscal_comments(self):
        return self._address_fiscal_comments

    @address_fiscal_comments.setter
    def address_fiscal_comments(self, value):
        self._address_fiscal_comments = value

    @property
    def phone(self):
        return self._phone

    @phone.setter
    def phone(self, value):
        self._phone = value

    @property
    def cellphone(self):
        return self._cellphone

    @cellphone.setter
    def cellphone(self, value):
        self._cellphone = value

    @property
    def email(self):
        return self._email

    @email.setter
    def email(self, value):
        self._email = value

    @property
    def reference(self):
        return self._reference

    @reference.setter
    def reference(self, value):
        self._reference = value

    @property
    def debt(self):
        return self._debt

    @debt.setter
    def debt(self, value):
        self._debt = value

    @property
    def remaining_credit(self):
        return self._remaining_credit

    @remaining_credit.setter
    def remaining_credit(self, value):
        self._remaining_credit = value

    @property
    def authorized_credit(self):
        return self._authorized_credit

    @authorized_credit.setter
    def authorized_credit(self, value):
        self._authorized_credit = value

    @property
    def store_credit(self):
        return self._store_credit

    @store_credit.setter
    def store_credit(self, value):
        self._store_credit = value

    @property
    def oldest_purchase_folio(self):
        return self._oldest_purchase_folio

    @oldest_purchase_folio.setter
    def oldest_purchase_folio(self, value):
        self._oldest_purchase_folio = value

    @property
    def oldest_purchase_days(self):
        return self._oldest_purchase_days

    @oldest_purchase_days.setter
    def oldest_purchase_days(self, value):
        self._oldest_purchase_days = value

    @property
    def credit_block(self):
        return self._credit_block

    @credit_block.setter
    def credit_block(self, value):
        self._credit_block = value

    @property
    def payment_term_name(self):
        return self._payment_term_name

    @payment_term_name.setter
    def payment_term_name(self, value):
        self._payment_term_name = value

    def settear_valores_consulta(self):
        if self.consulta:
            consulta = self.consulta

            self.business_entity_id =consulta["BusinessEntityID"]
            self.customer_id =consulta["CustomerID"]
            self.commercial_name =consulta["CommercialName"]
            self.official_name =consulta["OfficialName"]
            self.zone_name =consulta["ZoneName"]
            self.forma_pago =consulta["FormaPago"]
            self.metodo_pago =consulta["MetodoPago"]
            self.receptor_uso_cfdi =consulta["ReceptorUsoCFDI"]
            self.official_number =consulta["OfficialNumber"]
            self.official_number_backup =consulta["OfficialNumberBackup"]
            self.cif =consulta["Cif"]
            self.reference =consulta["Reference"]
            self.debt =consulta["Debt"]
            self.zone_id =consulta["ZoneID"]
            self.customer_type_id =consulta["CustomerTypeID"]
            self.customer_type_name =consulta["CustomerTypeName"]
            self.payment_term_id =consulta["PaymentTermID"]
            self.oldest_purchase_folio =consulta["OldestPurchaseFolio"]
            self.oldest_purchase_days =consulta["OldestPurchaseDays"]
            self.store_credit =consulta["StoreCredit"]
            self.documents_with_balance =consulta["DocumentsWithBalance"]
            self.company_type_name =consulta["CompanyTypeName"]
            self.authorized_credit =consulta["AuthorizedCredit"]
            self.remaining_credit =consulta["RemainingCredit"]
            self.credit_comments =consulta["CreditComments"]
            self.cayal_customer_type_id =consulta["CayalCustomerTypeID"]
            self.credit_block =consulta["CreditBlock"]
            self.payment_term_name =consulta["PaymentTermName"]
            self.address_fiscal_detail_id =consulta["AddressFiscalDetailID"]
            self.address_fiscal_city =consulta["AddressFiscalCity"]
            self.address_fiscal_zip_code =consulta["AddressFiscalZipCode"]
            self.address_fiscal_municipality =consulta["AddressFiscalMunicipality"]
            self.address_fiscal_state_province =consulta["AddressFiscalStateProvince"]
            self.address_fiscal_street =consulta["AddressFiscalStreet"]
            self.address_fiscal_ext_number =consulta["AddressFiscalExtNumber"]
            self.address_fiscal_comments =consulta["AddressFiscalComments"]
            self.email =consulta["Email"]
            self.phone =consulta["Phone"]
            self.cellphone =consulta["CellPhone"]
            self.customer_category =consulta["CustomerCategory"]
            self.delivery_type_id =consulta["DeliveryTypeID"]
            self.addresses = consulta["Addresses"]
            self.depots = consulta["Depots"]
            self.delivery_cost = consulta['DeliveryCost']
            self.coupons_mount = consulta['CouponsMount']
            self.remaining_coupons = consulta['RemainingCoupons']
            self.coupons_mount_debt = consulta['CouponsMountDebt']
            self.coupons_block = consulta['CouponsBlock']
            self.coupons = consulta['Coupons']
    
    def add_deleted_address(self, address_id):
        if address_id not in self._deleted_addresses:
            self._deleted_addresses.append(address_id)
    
    def add_address_detail(self, detail):
        """
        detail: dict con la información de la dirección
        """
        if isinstance(detail, dict):
            self._addresses_details.append(detail)
        else:
            raise ValueError("address detail debe ser un diccionario")
        
    def add_address_detail_backup(self, detail):
        """
        detail: dict con la información de la dirección
        """
        if isinstance(detail, dict):
            self._addresses_details_backup.append(detail)
        else:
            raise ValueError("address detail debe ser un diccionario")

    def add_fiscal_detail_backup(self, detail):
        """
        detail: dict con la información de la dirección
        """
        if isinstance(detail, dict):
            self._fiscal_detail_backup.append(detail)
        else:
            raise ValueError("fiscal detail debe ser un diccionario")

    # --- NEW: register DireccionAdicional instances ---
    def register_additional_address_instance(self, instance):
        self._additional_address_instances.append(instance)

    @property
    def additional_address_instances(self):
        return self._additional_address_instances
    