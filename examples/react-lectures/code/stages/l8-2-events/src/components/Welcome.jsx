// Child: components/Welcome.jsx
export default function Welcome({name})
{
  function handleClick() {
    alert(`Hello ${name}`);
  }

  return (
    <button onClick={handleClick}>
      Say hello
    </button>
  );

}
