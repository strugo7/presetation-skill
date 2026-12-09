// Father: App.jsx
import Welcome from './components/Welcome';
export default function App() {
  return (
    <div>
      <h1>My First React App</h1>
      <p>Hello React!</p>
      <Welcome name="Dana"/>
      <Welcome name="Noa"/>
      <Welcome name="Yosi"/>
    </div>
  );
}
