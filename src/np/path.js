// Where the packed files live; the mark behind the name changes only when their content does.
export const np = name => `${import.meta.env.BASE_URL}np/${name}?${__NP__}`;
