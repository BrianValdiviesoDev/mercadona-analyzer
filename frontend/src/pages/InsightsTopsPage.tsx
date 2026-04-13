import { useEffect, useState } from "react";
import { DataGrid, type GridColDef } from "@mui/x-data-grid";
import { Box, Typography, Chip, Button } from "@mui/material";
import DownloadIcon from "@mui/icons-material/Download";
import { fetchInsightsTops } from "../api/client";
import type { TopProductRow } from "../types";

const MEDAL: Record<number, string> = { 1: "🥇", 2: "🥈", 3: "🥉" };

const columns: GridColDef<TopProductRow>[] = [
  {
    field: "rank",
    headerName: "#",
    width: 60,
    renderCell: ({ value }) => MEDAL[value as number] ?? value,
  },
  { field: "name", headerName: "Producto", flex: 1, minWidth: 200 },
  {
    field: "veces_comprado",
    headerName: "Veces",
    width: 100,
    type: "number",
    renderCell: ({ value }) => (
      <Chip label={value} size="small" color="success" variant="outlined" />
    ),
  },
  {
    field: "unidades_total",
    headerName: "Unidades",
    width: 110,
    type: "number",
    valueFormatter: (value: number) => value.toFixed(1),
  },
  {
    field: "precio_medio",
    headerName: "P. medio",
    width: 120,
    type: "number",
    valueFormatter: (value: number | null) =>
      value != null ? `${value.toFixed(2)} €` : "—",
  },
  {
    field: "gasto_total",
    headerName: "Gasto total",
    width: 130,
    type: "number",
    renderCell: ({ value }) => (
      <Typography variant="body2" sx={{ fontWeight: 600, color: "success.main" }}>
        {(value as number).toFixed(2)} €
      </Typography>
    ),
  },
];

export default function InsightsTopsPage() {
  const [rows, setRows] = useState<TopProductRow[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchInsightsTops()
      .then(setRows)
      .finally(() => setLoading(false));
  }, []);

  return (
    <Box>
      <Box sx={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", mb: 0.5 }}>
        <Typography variant="h5" sx={{ fontWeight: 700 }}>
          Top 25 productos
        </Typography>
        <Button
          variant="outlined"
          size="small"
          startIcon={<DownloadIcon />}
          href="/api/insights/tops/names.csv"
          download="alimentos-90dias.csv"
        >
          CSV nombres
        </Button>
      </Box>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        Los más comprados en los últimos 90 días
      </Typography>
      <DataGrid
        rows={rows}
        columns={columns}
        getRowId={(r) => r.rank}
        loading={loading}
        autoHeight
        hideFooter={rows.length <= 25}
        disableRowSelectionOnClick
      />
    </Box>
  );
}
