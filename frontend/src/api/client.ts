import axios from "axios";
import type { TicketRow, TicketDetail, AlimentoRow, RecentProductRow, TopProductRow } from "../types";

const http = axios.create({ baseURL: "" });

export const fetchTickets = (): Promise<TicketRow[]> =>
  http.get("/api/tickets").then((r) => r.data);

export const fetchTicket = (id: string): Promise<TicketDetail> =>
  http.get(`/api/tickets/${id}`).then((r) => r.data);

export const fetchAlimentos = (): Promise<AlimentoRow[]> =>
  http.get("/api/alimentos").then((r) => r.data);

export const fetchInsightsRecent = (): Promise<RecentProductRow[]> =>
  http.get("/api/insights/recent").then((r) => r.data);

export const fetchInsightsTops = (): Promise<TopProductRow[]> =>
  http.get("/api/insights/tops").then((r) => r.data);
