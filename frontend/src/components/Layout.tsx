import {
  Box,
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
import { useNavigate, useLocation, Outlet } from "react-router-dom";

const DRAWER_WIDTH = 220;

const NAV_ITEMS = [
  { label: "Tickets", path: "/tickets", icon: <ReceiptLongIcon /> },
  { label: "Alimentos", path: "/alimentos", icon: <SetMealIcon /> },
];

export default function Layout() {
  const navigate = useNavigate();
  const { pathname } = useLocation();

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
          {NAV_ITEMS.map((item) => (
            <ListItemButton
              key={item.path}
              selected={pathname.startsWith(item.path)}
              onClick={() => navigate(item.path)}
              sx={{
                "&.Mui-selected": {
                  bgcolor: "#e8f5e9",
                  borderRight: "3px solid #2e7d32",
                  "& .MuiListItemIcon-root": { color: "#2e7d32" },
                  "& .MuiListItemText-primary": { fontWeight: 700, color: "#2e7d32" },
                },
              }}
            >
              <ListItemIcon sx={{ minWidth: 40 }}>{item.icon}</ListItemIcon>
              <ListItemText primary={item.label} />
            </ListItemButton>
          ))}
        </List>
      </Drawer>

      <Box component="main" sx={{ flexGrow: 1, p: 3, overflow: "auto" }}>
        <Toolbar />
        <Outlet />
      </Box>
    </Box>
  );
}
