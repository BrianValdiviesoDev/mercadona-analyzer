import { useState } from "react";
import {
  Box,
  Collapse,
  Drawer,
  List,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Toolbar,
  AppBar,
  Typography,
  Divider,
} from "@mui/material";
import ReceiptLongIcon from "@mui/icons-material/ReceiptLong";
import SetMealIcon from "@mui/icons-material/SetMeal";
import InsightsIcon from "@mui/icons-material/Insights";
import CalendarMonthIcon from "@mui/icons-material/CalendarMonth";
import EmojiEventsIcon from "@mui/icons-material/EmojiEvents";
import ExpandLessIcon from "@mui/icons-material/ExpandLess";
import ExpandMoreIcon from "@mui/icons-material/ExpandMore";
import { useNavigate, useLocation, Outlet } from "react-router-dom";

const DRAWER_WIDTH = 220;

const SELECTED_STYLE = {
  "&.Mui-selected": {
    bgcolor: "#e8f5e9",
    borderRight: "3px solid #2e7d32",
    "& .MuiListItemIcon-root": { color: "#2e7d32" },
    "& .MuiListItemText-primary": { fontWeight: 700, color: "#2e7d32" },
  },
};

export default function Layout() {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [insightsOpen, setInsightsOpen] = useState(
    pathname.startsWith("/insights")
  );

  return (
    <Box sx={{ display: "flex", height: "100vh" }}>
      <AppBar
        position="fixed"
        sx={{ zIndex: (theme) => theme.zIndex.drawer + 1, bgcolor: "#1b5e20" }}
      >
        <Toolbar>
          <Typography variant="h6" sx={{ fontWeight: 700, letterSpacing: 1 }}>
            🛒 Mercadona Tracker
          </Typography>
        </Toolbar>
      </AppBar>

      <Drawer
        variant="permanent"
        sx={{
          width: DRAWER_WIDTH,
          flexShrink: 0,
          "& .MuiDrawer-paper": { width: DRAWER_WIDTH, boxSizing: "border-box" },
        }}
      >
        <Toolbar />
        <Divider />
        <List disablePadding>
          <ListItemButton
            selected={pathname.startsWith("/tickets")}
            onClick={() => navigate("/tickets")}
            sx={SELECTED_STYLE}
          >
            <ListItemIcon sx={{ minWidth: 40 }}>
              <ReceiptLongIcon />
            </ListItemIcon>
            <ListItemText primary="Tickets" />
          </ListItemButton>

          <ListItemButton
            selected={pathname.startsWith("/alimentos")}
            onClick={() => navigate("/alimentos")}
            sx={SELECTED_STYLE}
          >
            <ListItemIcon sx={{ minWidth: 40 }}>
              <SetMealIcon />
            </ListItemIcon>
            <ListItemText primary="Alimentos" />
          </ListItemButton>

          <Divider />

          {/* Grupo Insights */}
          <ListItemButton
            onClick={() => setInsightsOpen((o) => !o)}
            sx={{ color: "text.secondary" }}
          >
            <ListItemIcon sx={{ minWidth: 40 }}>
              <InsightsIcon />
            </ListItemIcon>
            <ListItemText primary="Insights" />
            {insightsOpen ? <ExpandLessIcon /> : <ExpandMoreIcon />}
          </ListItemButton>

          <Collapse in={insightsOpen} unmountOnExit>
            <List disablePadding>
              <ListItemButton
                selected={pathname === "/insights/recent"}
                onClick={() => navigate("/insights/recent")}
                sx={{ pl: 4, ...SELECTED_STYLE }}
              >
                <ListItemIcon sx={{ minWidth: 36 }}>
                  <CalendarMonthIcon fontSize="small" />
                </ListItemIcon>
                <ListItemText
                  primary="Últimos 90 días"
                  slotProps={{ primary: { variant: "body2" } }}
                />
              </ListItemButton>

              <ListItemButton
                selected={pathname === "/insights/tops"}
                onClick={() => navigate("/insights/tops")}
                sx={{ pl: 4, ...SELECTED_STYLE }}
              >
                <ListItemIcon sx={{ minWidth: 36 }}>
                  <EmojiEventsIcon fontSize="small" />
                </ListItemIcon>
                <ListItemText
                  primary="Tops"
                  slotProps={{ primary: { variant: "body2" } }}
                />
              </ListItemButton>
            </List>
          </Collapse>
        </List>
      </Drawer>

      <Box component="main" sx={{ flexGrow: 1, p: 3, overflow: "auto" }}>
        <Toolbar />
        <Outlet />
      </Box>
    </Box>
  );
}
