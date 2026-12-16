## 2. Divide and Conquer

**Principle:** Break large problems and codebases into smaller, coherent parts that can be understood, developed, and verified independently.

Split software into related components, modules, services, or applications with clear responsibilities and interfaces. The objective is not to create as many pieces as possible, but to keep each development task and its required context small enough to reason about effectively. This is especially valuable in AI-assisted development, where focused context can reduce confusion and improve the quality of changes.

**In practice:**
- Identify natural boundaries based on responsibilities and business capabilities.
- Define clear contracts between parts.
- Work on one bounded component or behavior at a time.
- Keep the code and documentation needed for each task focused.
- Integrate and test the parts together regularly.
- Avoid splitting a simple application into distributed services without a real need.

**Guiding question:** *Can we solve this as a smaller, well-defined problem without losing sight of the whole?*

## 5. Incremental Development

**Principle:** Deliver software through small, working, verifiable increments rather than one large implementation.

Each increment should produce something that can be inspected, tested, or demonstrated. Small changes make mistakes easier to isolate, feedback easier to incorporate, and progress easier to measure. Incremental development also reduces the risk of spending substantial effort on the wrong solution.

**In practice:**
- Establish a minimal working baseline early.
- Implement one capability or vertical slice at a time.
- Keep the application runnable as it evolves.
- Test each increment before adding the next.
- Integrate frequently and record what changed.

**Guiding question:** *What is the smallest useful improvement we can build and validate next?*
