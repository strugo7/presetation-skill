function Welcome() {
  function handleClick() {
    alert("Hello");
  }
  return (
    <button onClick={handleClick}>
      Hello
    </button>
  );
}
