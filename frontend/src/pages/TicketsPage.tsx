import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { DataGrid, type GridColDef, type GridRenderCellParams } from "@mui/x-data-grid";
import { Box, Typography, Chip } from "@mui/material";
import { fetchTickets } from "../api/client";
import type { TicketRow } from "../types";

const columns: GridColDef<TicketRow>[] = [
  {
    field: "date",
    headerName: "Fecha",
    width: 130,
    valueFormatter: (value: string) =>
      value ? new Date(value).toLocaleDateString("es-ES") : "",
  },
  { field: "invoice_number", headerName: "Factura", width: 150 },
  { field: "store_city", headerName: "Ciudad", width: 140 },
  { field: "store_address", headerName: "Dirección", flex: 1, minWidth: 200 },
  {
    field: "total",
    headerName: "Total",
    width: 110,
    type: "number",
    valueFormatter: (value: number) => `${value.toFixed(2)} €`,
  },
  {
    field: "item_count",
    headerName: "Productos",
    width: 110,
    type: "number",
    renderCell: (params: GridRenderCellParams<TicketRow, number>) => (
      <Chip label={params.value} size="small" color="success" variant="outlined" />
    ),
  },
];

export default function TicketsPage() {
  const [rows, setRows] = useState<TicketRow[]>([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    fetchTickets()
      .then(setRows)
      .finally(() => setLoading(false));
  }, []);

  return (
    <Box>
      <Typography variant="h5" sx={{ fontWeight: 700, mb: 2 }}>
        Tickets
      </Typography>
      <DataGrid
        rows={rows}
        columns={columns}
        loading={loading}
        autoHeight
        pageSizeOptions={[25, 50, 100]}
        initialState={{ pagination: { paginationModel: { pageSize: 25 } } }}
        onRowClick={(params) => navigate(`/tickets/${params.row.id}`)}
        sx={{
          cursor: "pointer",
          "& .MuiDataGrid-row:hover": { bgcolor: "#f1f8e9" },
        }}
        disableRowSelectionOnClick
      />
    </Box>
  );
}
