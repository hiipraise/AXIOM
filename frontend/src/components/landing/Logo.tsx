import BrandMark from "../BrandMark";

export default function Logo() {
  return (
    <BrandMark
      className="h-7 w-7"
      withWordmark
      wordmarkClassName="font-display font-bold text-xl tracking-tight text-ink"
    />
  );
}
