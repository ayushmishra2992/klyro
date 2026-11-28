interface Props {
  question: string;
  currentWord: number;
}

/** Question text with the word currently being spoken highlighted. */
export default function QuestionText({ question, currentWord }: Props) {
  const words = question.split(" ");

  return (
    <h2 className="p-4 text-center text-base font-semibold leading-relaxed md:p-0 md:text-lg" aria-live="polite">
      {words.map((word, index) => (
        <span key={index} className={index === currentWord ? "text-brand transition-colors" : ""}>
          {word + " "}
        </span>
      ))}
    </h2>
  );
}
