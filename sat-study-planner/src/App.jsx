import { BrowserRoutes } from './BrowserRoutes';
import { AppProvider } from './hooks/useAppState';

function App() {
  return (
    <AppProvider>
      <BrowserRoutes />
    </AppProvider>
  );
}

export default App;