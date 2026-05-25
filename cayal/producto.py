class Producto:
    def __init__(self):

        self._consulta = {}

        self._product_name = ''
        self._product_key = ''
        self._quantity = 0
        self._category_1 = ''
        self._product_id = 0
        self._unit = ''
        self._clave_unidad = ''
        self._product_type_id = 0
        self._available_for_sale = 0
        self._clave_prod_serv = ''
        self._tax_type_id = 0
        self._price = 0.0
        self._cost = 0.0
        self._quantity_list = 0.0
        self._price_with_taxes = 0.0
        self._taxes = 0.0
        self._price_list = 0
        self._offered_type_id = 0
        self._previous_offer_price = 0.0
        self._previous_offer_price_with_taxes = 0.0
        self._offered_type_text = ''
        self._depot_id = 0
        self._capture_type_id = 0
        self._module_id = 0

    @property
    def consulta(self):
        return self._consulta

    @consulta.setter
    def consulta(self, value):
        self._consulta = value

    @property
    def taxes(self):
        return self._taxes

    @taxes.setter
    def taxes(self, value):
        self._taxes = value

    @property
    def offered_type_text(self):
        return self._offered_type_text

    @offered_type_text.setter
    def offered_type_text(self, value):
        self._offered_type_text = value

    @property
    def previous_offer_price_with_taxes(self):
        return self._previous_offer_price_with_taxes

    @previous_offer_price_with_taxes.setter
    def previous_offer_price_with_taxes(self, value):
        self._previous_offer_price_with_taxes = value

    @property
    def previous_offer_price(self):
        return self._previous_offer_price

    @previous_offer_price.setter
    def previous_offer_price(self, value):
        self._previous_offer_price = value

    @property
    def offered_type_id(self):
        return self._offered_type_id

    @offered_type_id.setter
    def offered_type_id(self, value):
        self._offered_type_id = value

    @property
    def price_list(self):
        return self._price_list

    @price_list.setter
    def price_list(self, value):
        self._price_list = value

    @property
    def price_with_taxes(self):
        return self._price_with_taxes

    @price_with_taxes.setter
    def price_with_taxes(self, value):
        self._price_with_taxes = value

    @property
    def quantity_list(self):
        return self._quantity_list

    @quantity_list.setter
    def quantity_list(self, value):
        self._quantity_list = value

    @property
    def price(self):
        return self._price

    @price.setter
    def price(self, value):
        self._price = value

    @property
    def cost(self):
        return self._cost

    @cost.setter
    def cost(self, value):
        self._cost = value

    @property
    def product_name(self):
        return self._product_name

    @product_name.setter
    def product_name(self, value):
        self._product_name = value

    @property
    def product_key(self):
        return self._product_key

    @product_key.setter
    def product_key(self, value):
        self._product_key = value

    @property
    def quantity(self):
        return self._quantity

    @quantity.setter
    def quantity(self, value):
        self._quantity = value

    @property
    def category_1(self):
        return self._category_1

    @category_1.setter
    def category_1(self, value):
        self._category_1 = value

    @property
    def product_id(self):
        return self._product_id

    @product_id.setter
    def product_id(self, value):
        self._product_id = value

    @property
    def unit(self):
        return self._unit

    @unit.setter
    def unit(self, value):
        self._unit = value

    @property
    def clave_unidad(self):
        return self._clave_unidad

    @clave_unidad.setter
    def clave_unidad(self, value):
        self._clave_unidad = value

    @property
    def product_type_id(self):
        return self._product_type_id

    @product_type_id.setter
    def product_type_id(self, value):
        self._product_type_id = value

    @property
    def available_for_sale(self):
        return self._available_for_sale

    @available_for_sale.setter
    def available_for_sale(self, value):
        self._available_for_sale = value

    @property
    def clave_prod_serv(self):
        return self._clave_prod_serv

    @clave_prod_serv.setter
    def clave_prod_serv(self, value):
        self._clave_prod_serv = value

    @property
    def tax_type_id(self):
        return self._tax_type_id

    @tax_type_id.setter
    def tax_type_id(self, value):
        self._tax_type_id = value

    @property
    def depot_id(self):
        return self._depot_id

    @depot_id.setter
    def depot_id(self, value):
        self._depot_id = value

    @property
    def capture_type_id(self):
        return self._capture_type_id

    @capture_type_id.setter
    def capture_type_id(self, value):
        self._capture_type_id = value

    @property
    def module_id(self):
        return self._module_id

    @module_id.setter
    def module_id(self, value):
        self._module_id = value


    def settear_valores_producto(self):

        if self.consulta:
            consulta = self.consulta

            self.product_name = consulta.get('ProductName','')
            self.product_key = consulta.get('ProductKey','')
            self.quantity =consulta.get('Quantity', 0)
            self.category_1 = consulta.get('Category1','')
            self.product_id =consulta.get('ProductID', 0)
            self.unit = consulta.get('Unit','')
            self.clave_unidad = consulta.get('ClaveUnidad','')
            self.product_type_id =consulta.get('ProductTypeID', 1)
            self.available_for_sale =consulta.get('AvailableForSale', 0)
            self.clave_prod_serv = consulta.get('','')
            self.tax_type_id =consulta.get('TaxTypeID','')
            self.price = consulta.get('UnitPrice', 0)
            self.cost = consulta.get('CostPrice','')
            self.quantity_list = consulta.get('QuantityList', 0)
            self.price_with_taxes = consulta.get('PriceWithTaxes', 0)
            self.taxes = consulta.get('Taxes', 0)
            self.price_list =consulta.get('PriceList', 0)
            self.offered_type_id =consulta.get('OfferedTypeID', 0)
            self.previous_offer_price = consulta.get('PreviousOfferPrice', 0)
            self.previous_offer_price_with_taxes = consulta.get('PreviousOfferPriceWithTaxes',0)
            self.offered_type_text = consulta.get('OfferedTypeText','')
            self.depot_id =consulta.get('DepotID',2)
            self.capture_type_id =consulta.get('CapureTypeID',0)
            self.module_id =consulta.get('ModuleID', 0)