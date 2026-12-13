# Legacy SITER Academy content recovery

**Work branch:** `feature/legacy-content-restoration`  
**Recovery date:** 13 December 2026  
**Current English route inventory:** 192 pages (183 existing routes plus 9 restored routes)

## Recovery method and limits

The former `siteracademy.no` site no longer serves its original WordPress pages or media library; requests now reach a parked-domain page. A complete database export, WordPress REST API, original media directory and authoritative legacy sitemap were therefore not available.

The restoration used:
- Search-indexed text from legacy SITER pages and articles.
- Search-indexed text extracted from historic syllabus and event PDFs.
- The legacy site navigation/menu and information preserved in the current repository.
- Current official product and public-service documentation where a legacy technology reference had become dated.

This is a source-based reconstruction, not a full WordPress database import. Exact original layouts, some page body text, the full historic event-photo gallery and a verified staff directory could not be recovered. The new pages say so instead of inventing people, photos, course dates or claims.

## Restored legacy sections

| Legacy topic | Current English route | Treatment |
| --- | --- | --- |
| AI Powered Teaching | `/en/ai-powered-teaching/` | Rebuilt as a practical guide to instructor-led, responsible AI-supported learning. |
| Why Microsoft Azure | `/en/why-microsoft-azure/` | Restored as a role-selection and cloud-skills guide; current partner status is not asserted. |
| Connect Academic Team | `/en/connect-academic-team/` | Restored for universities, faculty, student groups and research teams, with a proposal checklist. No staff names invented. |
| Past Event Gallery | `/en/past-event-gallery/` | Rebuilt as a text archive from the retrievable 2026 Mega Symposium programme. Original gallery photos could not be recovered. |
| Testimonials | `/en/testimonials/` | Preserves the three named learner feedback items as historical, paraphrased testimonials. Not presented as current-cohort reviews or guaranteed outcomes. |
| Europe News | `/en/europe-news/` | Replaces the old “News loading” placeholder with official EURES/job-search links and a vacancy-verification guide. It is not represented as a live news feed. |
| .NET article | `/en/blogs/dotnet-platform-for-modern-applications/` | Updates old .NET article content to modern .NET terminology and practical development work. |
| Microsoft Entra ID article | `/en/blogs/microsoft-entra-id-cloud-application-security/` | Updates old identity/security article with SSO, MFA, Conditional Access, app identities and least privilege. |
| Continuous learning article | `/en/blogs/continuous-learning-in-technology-careers/` | Refreshes the former career article with a role-based 30-day learning cycle and portfolio evidence. |

## Recovered programme material

The following content has been added to the existing programme pages. It is explicitly labelled as historical syllabus context; it does not claim that the same syllabus, price, schedule, duration, lab access or certificate is currently offered.

| Historic source | Current routes enriched | Recovered subject matter |
| --- | --- | --- |
| ST-403 Microsoft Azure Cloud Engineer (June 2025) | `/en/microsoft-cloud-engineer/`, `/en/microsoft-azure-administrator/`, `/en/azure-developer/`, `/en/azure-security-engineer/`, `/en/microsoft-certifications/` | Azure foundations, Entra ID, governance and RBAC, PowerShell/CLI/templates, VNets/NSGs, DNS, routing, load balancing, storage, VMs, backup, monitoring, Defender for Cloud, App Service, Functions, containers, APIs, managed identity, Key Vault and event messaging. |
| ST-404 Artificial Intelligence and Data Engineer (June 2025) | `/en/ai-data-engineer/`, `/en/ai-engineer/` | Git, C#, Python, .NET/EF Core, SQL, Azure, computer vision, NLP, Document Intelligence, knowledge mining, generative AI, prompt engineering, RAG and Microsoft Fabric topics. |
| ST-406 Data Engineer (June 2025) | `/en/data-engineer/` | Fabric Lakehouse, Spark, Delta Lake, Dataflow Gen2, orchestration, medallion architecture, real-time Eventstreams/Eventhouse, warehouse, CI/CD, security/monitoring and Power BI modelling/DAX. |
| PL-300 Data Analyst plan (January 2025) | `/en/power-bi-training-courses/` | Data analysis workflow, SQL/Excel/application sources, star-schema modelling, report UX, Power Query, DAX, workspaces, model security and a historic applied project. The old exam schedule is not treated as current. |
| Full Stack and Cloud Engineer learner CV template (June 2025) | `/en/full-stack-development-cloud-engineering/` | Historical skills map including C#, ASP.NET Web API, SQL, Figma, HTML/CSS/JavaScript, React, Azure, Entra ID, Keycloak, Git and Agile. Not a current duration or module guarantee. |
| Network Security legacy listing | `/en/network-security/` | Defensive network security, authorised labs, Cisco Packet Tracer and framework awareness. Historic 12-hour/price/weekend details were not copied as current offers. |

## Event and service recovery

- The legacy menu identified an ICETBDT conference item and a Past Event Gallery; exact historical records and photos for ICETBDT were not recovered.
- The Mega Symposium programme (20–25 April 2026) described talks, panels, workshops, research presentations, bootcamps, cloud labs and networking. Its dates are in the past and the archive labels them accordingly.
- The symposium document described AI/ML, Azure/cloud, full-stack, data engineering, DevOps and cybersecurity lab themes. `/en/training-labs/` now explains what those exercises can involve and what learners should confirm before enrolment.
- Existing pages for Cisco, CyberOps, Linux, Europe Master Certification, e-Learning, e-Map, career guidance, short programmes and research were reviewed and retained where their current text was already specific and transparent. Their present availability, official certification alignment and fees still require confirmation.

## Quality and discovery changes

- Removed the repetitive dated `data-content-refresh` append block from every English page where it existed; all 192 English page files were checked individually. Original page bodies were retained.
- Added the six restored sections and three refreshed article routes to `locales/route-manifest.json`; English routes now total 192.
- Added all nine routes to `sitemap.xml`, with the same 22-language alternate structure used by the site. Non-English sites remain landing-page-only, not translated full-page copies.
- Updated homepage, About, Courses, Blogs, Insights and Contact pages to make the restored content discoverable.
- Internal route targets were checked against the repository tree.

## Claims deliberately not carried forward

Older website material contained dates that have passed, outdated exam codes and technology versions, historical prices, old timetables, and partner/accreditation phrasing. These were not presented as current facts. Course completion, vendor certification, academic qualification, job placement and immigration outcomes are kept distinct.

## Remaining legacy items to verify if original files become available

1. Original full-page WordPress export and exact legacy page body copy.
2. Full event photo gallery, captions, speaker/attendee permissions and complete ICETBDT records.
3. Current named academic/staff contact directory.
4. Original Cisco, CyberOps, Linux, Language Studies and Europe Master programme PDFs and current programme approval/availability.
5. Whether the old e-Learning, Talent Pool, e-Map and other service portals are currently active and what their current access terms are.

Do not interpret the historical sources or this reconstruction as confirmation that an archived course, vendor partnership, portal, event or service is currently available.
