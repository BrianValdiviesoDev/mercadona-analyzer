export interface TicketRow {
  id: string;
  invoice_number: string;
  date: string;
  store_address: string | null;
  store_city: string | null;
  total: number;
  item_count: number;
}

export interface ItemRow {
  id: number;
  name: string;
  quantity: number;
  unit_price: number | null;
  total_price: number;
}

export interface TicketDetail extends Omit<TicketRow, "item_count"> {
  items: ItemRow[];
}

export interface RecentProductRow {
  name: string;
  veces_comprado: number;
  gasto_total: number;
  ultima_compra: string;
  ultimo_precio: number | null;
}

export interface TopProductRow {
  rank: number;
  name: string;
  veces_comprado: number;
  unidades_total: number;
  gasto_total: number;
  precio_medio: number | null;
}

export interface AlimentoRow {
  id: number;
  name: string;
  primera_compra: string;
  ultima_compra: string | null;
  ultimo_precio: number | null;
  precio_mas_alto: number | null;
  precio_mas_bajo: number | null;
  precio_medio: number | null;
  unidades_compradas: number | null;
  frecuencia_media_dias: number | null;
  categoria: string | null;
}
