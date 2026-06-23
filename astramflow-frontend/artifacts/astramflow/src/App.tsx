import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "@/components/ui/toaster";
import CommandCenter from "@/pages/CommandCenter";

const queryClient = new QueryClient();

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <CommandCenter />
      <Toaster />
    </QueryClientProvider>
  );
}

export default App;
