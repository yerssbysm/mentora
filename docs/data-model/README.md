# Data model (Section 4 of the documentation)

SQLite database `app.db`, 20 tables. Crow's foot notation; numbers at the line ends give the multiplicity:
1 = exactly one, 0..1 = zero or one, 0..* = zero or more, 1..* = one or more. Dashed line = optional foreign key.

**Lucidchart (editable diagrams, 5 pages):** https://lucid.app/lucidchart/7b6179af-26a3-4a04-82a6-fb5cc3707844/edit?viewport_loc=233%2C-36%2C2351%2C1252%2C7vVGnoDXI96rr&invitationId=inv_615f2784-5d60-403a-a551-8dea4101d472

| File | What it shows |
|---|---|
| `Mentora_data_model.drawio` | editable diagrams (5 pages) – import into Lucidchart: Import → draw.io |
| `er_overview.png` | all 20 tables and their relationships (Figure 4.1) |
| `er_1_users_catalog.png` | users, student profile, courses, topics (Figure 4.2) |
| `er_2_materials.png` | materials, progress, ratings, flags (Figure 4.3) |
| `er_3_quizzes.png` | quizzes, questions, results, answers (Figure 4.4) |
| `er_4_notif_plan_chat.png` | notifications, study plan, AI assistant chat (Figure 4.5) |
| `er-diagram.png` | the complete schema on one picture (first version) |

![Overview](er_overview.png)
