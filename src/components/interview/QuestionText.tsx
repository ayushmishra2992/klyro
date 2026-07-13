interface Props {
  question: string;

  currentWord: number;
}

export default function QuestionText({
  question,
  currentWord,
}: Props) {
  const words = question.split(" ");

  return (
    <h2 className="text-center text-md
md:text-lg font-semibold leading-relaxed p-5 md:p-0 ">
      {words.map((word, index) => (
        <span
          key={index}
          className={
            index === currentWord ? "text-primary transition-colors" : ""
          }
        >
          {word + " "}
        </span>
      ))}
    </h2>
  );
}
