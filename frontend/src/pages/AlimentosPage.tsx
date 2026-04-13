import { useEffect, useState } from "react";
import { DataGrid, type GridColDef } from "@mui/x-data-grid";
import { Box, Typography, Chip } from "@mui/material";
import { fetchAlimentos } from "../api/client";
import type { AlimentoRow } from "../types";

const fmt = (value: number | null, suffix = "€") =>
  value != null ? `${value.toFixed(2)} ${suffix}` : "—";

const columns: GridColDef<AlimentoRow>[] = [
  { field: "name", headerName: "Producto", flex: 1, minWidth: 200 },
  {
    field: "primera_compra",
    headerName: "Primera compra",
    width: 150,
    valueFormatter: (value: string) =>
      value ? new Date(value).toLocaleDateString("es-ES") : "—",
  },
  {
    field: "ultima_compra",
    headerName: "Última compra",
    width: 150,
    valueFormatter: (value: string | null) =>
      value ? new Date(value).toLocaleDateString("es-ES") : "—",
  },
  {
    field: "ultimo_precio",
    headerName: "Último precio",
    width: 130,
    type: "number",
    valueFormatter: (value: number | null) => fmt(value),
  },
  {
    field: "precio_medio",
    headerName: "P. medio",
    width: 120,
    type: "number",
    valueFormatter: (value: number | null) => fmt(value),
  },
  {
    field: "precio_mas_bajo",
    headerName: "P. mínimo",
    width: 120,
    type: "number",
    valueFormatter: (value: number | null) => fmt(value),
  },
  {
    field: "precio_mas_alto",
    headerName: "P. máximo",
    width: 120,
    type: "number",
    valueFormatter: (value: number | null) => fmt(value),
  },
  {
    field: "unidades_compradas",
    headerName: "Unidades",
    width: 110,
    type: "number",
    valueFormatter: (value: number | null) =>
      value != null ? value.toFixed(1) : "—",
  },
  {
    field: "frecuencia_media_dias",
    headerName: "Frec. (días)",
    width: 120,
    type: "number",
    valueFormatter: (value: number | null) =>
      value != null ? `${value.toFixed(0)} d` : "—",
  },
  {
    field: "categoria",
    headerName: "Categoría",
    width: 150,
    renderCell: ({ value }) =>
      value ? (
        <Chip label={value} size="small" variant="outlined" color="primary" />
      ) : null,
  },
];

export default function AlimentosPage() {
  const [rows, setRows] = useState<AlimentoRow[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchAlimentos()
      .then(setRows)
      .finally(() => setLoading(false));
  }, []);

  return (
    <Box>
      <Typography variant="h5" sx={{ fontWeight: 700, mb: 2 }}>
        Alimentos
      </Typography>
      <DataGrid
        rows={rows}
        columns={columns}
        loading={loading}
        autoHeight
        pageSizeOptions={[25, 50, 100]}
        initialState={{ pagination: { paginationModel: { pageSize: 25 } } }}
        disableRowSelectionOnClick
      />
    </Box>
  );
}
