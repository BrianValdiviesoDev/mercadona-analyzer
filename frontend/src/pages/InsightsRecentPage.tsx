import { useEffect, useState } from "react";
import { DataGrid, type GridColDef } from "@mui/x-data-grid";
import { Box, Typography } from "@mui/material";
import { fetchInsightsRecent } from "../api/client";
import type { RecentProductRow } from "../types";

const columns: GridColDef<RecentProductRow>[] = [
  { field: "name", headerName: "Producto", flex: 1, minWidth: 200 },
  {
    field: "ultima_compra",
    headerName: "Última compra",
    width: 150,
    valueFormatter: (value: string) =>
      new Date(value).toLocaleDateString("es-ES"),
  },
  {
    field: "veces_comprado",
    headerName: "Veces",
    width: 100,
    type: "number",
  },
  {
    field: "ultimo_precio",
    headerName: "Último precio",
    width: 130,
    type: "number",
    valueFormatter: (value: number | null) =>
      value != null ? `${value.toFixed(2)} €` : "—",
  },
  {
    field: "gasto_total",
    headerName: "Gasto total",
    width: 130,
    type: "number",
    valueFormatter: (value: number) => `${value.toFixed(2)} €`,
  },
];

export default function InsightsRecentPage() {
  const [rows, setRows] = useState<RecentProductRow[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchInsightsRecent()
      .then(setRows)
      .finally(() => setLoading(false));
  }, []);

  return (
    <Box>
      <Typography variant="h5" sx={{ fontWeight: 700, mb: 0.5 }}>
        Últimos 90 días
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        Productos comprados desde el{" "}
        {new Date(Date.now() - 90 * 24 * 60 * 60 * 1000).toLocaleDateString("es-ES")}
      </Typography>
      <DataGrid
        rows={rows}
        columns={columns}
        getRowId={(r) => r.name}
        loading={loading}
        autoHeight
        pageSizeOptions={[25, 50, 100]}
        initialState={{ pagination: { paginationModel: { pageSize: 25 } } }}
        disableRowSelectionOnClick
      />
    </Box>
  );
}
