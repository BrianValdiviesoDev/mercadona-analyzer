import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { DataGrid, type GridColDef } from "@mui/x-data-grid";
import {
  Box,
  Typography,
  Button,
  Paper,
  Grid,
  Divider,
  Skeleton,
} from "@mui/material";
import ArrowBackIcon from "@mui/icons-material/ArrowBack";
import { fetchTicket } from "../api/client";
import type { TicketDetail, ItemRow } from "../types";

const columns: GridColDef<ItemRow>[] = [
  { field: "name", headerName: "Producto", flex: 1, minWidth: 200 },
  {
    field: "quantity",
    headerName: "Cantidad",
    width: 110,
    type: "number",
    valueFormatter: (value: number) => value?.toFixed(3),
  },
  {
    field: "unit_price",
    headerName: "P. unitario",
    width: 120,
    type: "number",
    valueFormatter: (value: number | null) =>
      value != null ? `${value.toFixed(2)} €` : "—",
  },
  {
    field: "total_price",
    headerName: "Total",
    width: 110,
    type: "number",
    valueFormatter: (value: number) => `${value.toFixed(2)} €`,
  },
];

function InfoField({ label, value }: { label: string; value?: string | null }) {
  return (
    <Box>
      <Typography variant="caption" color="text.secondary">
        {label}
      </Typography>
      <Typography variant="body1">{value || "—"}</Typography>
    </Box>
  );
}

export default function TicketDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [ticket, setTicket] = useState<TicketDetail | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!id) return;
    fetchTicket(id)
      .then(setTicket)
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) {
    return (
      <Box>
        <Skeleton variant="text" width={200} height={40} />
        <Skeleton variant="rectangular" height={200} sx={{ mt: 2 }} />
      </Box>
    );
  }

  if (!ticket) {
    return <Typography>Ticket no encontrado.</Typography>;
  }

  const formattedDate = new Date(ticket.date).toLocaleDateString("es-ES", {
    weekday: "long",
    year: "numeric",
    month: "long",
    day: "numeric",
  });

  return (
    <Box>
      <Button
        startIcon={<ArrowBackIcon />}
        onClick={() => navigate("/tickets")}
        sx={{ mb: 2 }}
      >
        Volver a tickets
      </Button>

      <Typography variant="h5" sx={{ fontWeight: 700, mb: 2 }}>
        Ticket — {formattedDate}
      </Typography>

      <Paper variant="outlined" sx={{ p: 3, mb: 3 }}>
        <Grid container spacing={3}>
          <Grid size={{ xs: 12, sm: 6, md: 3 }}>
            <InfoField label="Nº Factura" value={ticket.invoice_number} />
          </Grid>
          <Grid size={{ xs: 12, sm: 6, md: 3 }}>
            <InfoField label="Ciudad" value={ticket.store_city} />
          </Grid>
          <Grid size={{ xs: 12, sm: 6, md: 3 }}>
            <InfoField label="Dirección" value={ticket.store_address} />
          </Grid>
          <Grid size={{ xs: 12, sm: 6, md: 3 }}>
            <Box>
              <Typography variant="caption" color="text.secondary">
                Total
              </Typography>
              <Typography variant="h6" sx={{ fontWeight: 700 }} color="success.main">
                {ticket.total.toFixed(2)} €
              </Typography>
            </Box>
          </Grid>
        </Grid>
      </Paper>

      <Divider sx={{ mb: 2 }} />

      <Typography variant="h6" sx={{ fontWeight: 600, mb: 1 }}>
        Productos ({ticket.items.length})
      </Typography>

      <DataGrid
        rows={ticket.items}
        columns={columns}
        autoHeight
        pageSizeOptions={[25, 50, 100]}
        initialState={{ pagination: { paginationModel: { pageSize: 25 } } }}
        disableRowSelectionOnClick
      />
    </Box>
  );
}
