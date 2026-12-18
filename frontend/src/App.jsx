import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Landing from "./pages/Landing";
import Dashboard from "./pages/Dashboard";
import CreateRecipe from "./pages/CreateRecipe";
import RecordRecipe from "./pages/RecordRecipe";
import UploadRecipe from "./pages/UploadRecipe";
import ProcessingPage from "./pages/ProcessingPage";
import RecipeResult from "./pages/RecipeResult";
import EditRecipe from "./pages/EditRecipe";
import MyRecipes from "./pages/MyRecipes";
import RecipeDetails from "./pages/RecipeDetails";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/create" element={<CreateRecipe />} />
        <Route path="/create/record" element={<RecordRecipe />} />
        <Route path="/create/upload" element={<UploadRecipe />} />
        <Route path="/recipes" element={<MyRecipes />} />
        <Route path="/recipes/:id" element={<RecipeDetails />} />
        <Route path="/recipes/:id/processing" element={<ProcessingPage />} />
        <Route path="/recipes/:id/result" element={<RecipeResult />} />
        <Route path="/recipes/:id/edit" element={<EditRecipe />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
