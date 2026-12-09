import Counter from './components/Counter';
import ProductCard from './components/ProductCard';
import Welcome from './components/Welcome';
export default function App() {
  return (
    <div>
      <ProductCard
        name="Laptop"
        price={2500}
      />
      <Welcome name="Dana" />
      <Counter />
    </div>
  );
}
