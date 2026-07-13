// "use client";

// interface Skill {
//   name: string;
//   score: number;
// }

// interface Props {
//   skills: Skill[];
// }

// export default function SkillBreakdown({ skills }: Props) {
//   return (
//     <div className="rounded-3xl border border-border bg-card p-8 shadow-sm">
//       <h2 className="mb-8 text-2xl font-semibold">Skill Breakdown</h2>

//       <div className="space-y-8">
//         {skills.map((skill) => (
//           <div key={skill.name}>
//             <div className="mb-3 flex items-center justify-between">
//               <span className="text-lg font-medium">{skill.name}</span>

//               <span className="font-bold text-primary">{skill.score}%</span>
//             </div>

//             <div className="h-4 overflow-hidden rounded-full bg-secondary">
//               <div
//                 className="h-full rounded-full bg-primary transition-all duration-1000"
//                 style={{
//                   width: `${skill.score}%`,
//                 }}
//               />
//             </div>
//           </div>
//         ))}
//       </div>
//     </div>
//   );
// }
