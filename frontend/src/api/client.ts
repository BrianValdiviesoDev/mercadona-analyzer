import axios from "axios";
import type { TicketRow, TicketDetail, AlimentoRow } from "../types";

const http = axios.create({ baseURL: "" });

export const fetchTickets = (): Promise<TicketRow[]> =>
  http.get("/api/tickets").then((r) => r.data);

export const fetchTicket = (id: string): Promise<TicketDetail> =>
  http.get(`/api/tickets/${id}`).then((r) => r.data);

export const fetchAlimentos = (): Promise<AlimentoRow[]> =>
  http.get("/api/alimentos").then((r) => r.data);
