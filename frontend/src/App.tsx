import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { createTheme, ThemeProvider, CssBaseline } from "@mui/material";
import Layout from "./components/Layout";
import TicketsPage from "./pages/TicketsPage";
import TicketDetailPage from "./pages/TicketDetailPage";
import AlimentosPage from "./pages/AlimentosPage";
import InsightsRecentPage from "./pages/InsightsRecentPage";
import InsightsTopsPage from "./pages/InsightsTopsPage";

const theme = createTheme({
  palette: {
    primary: { main: "#2e7d32" },
    success: { main: "#2e7d32" },
  },
  typography: {
    fontFamily: '"Inter", "Roboto", sans-serif',
  },
});

export default function App() {
  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Layout />}>
            <Route index element={<Navigate to="/tickets" replace />} />
            <Route path="tickets" element={<TicketsPage />} />
            <Route path="tickets/:id" element={<TicketDetailPage />} />
            <Route path="alimentos" element={<AlimentosPage />} />
            <Route path="insights/recent" element={<InsightsRecentPage />} />
            <Route path="insights/tops" element={<InsightsTopsPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </ThemeProvider>
  );
}
