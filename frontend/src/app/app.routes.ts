import { Routes } from '@angular/router';

import { Dashboard } from './dashboard/dashboard';
import { ClaimReadiness } from './claim-readiness/claim-readiness';
import { ClaimAppeal } from './claim-appeal/claim-appeal';
import { PolicyComparison } from './policy-comparison/policy-comparison';
import { PolicyAnalyzer } from './policy-analyzer/policy-analyzer';
import { HospitalBill } from './hospital-bill/hospital-bill';
import { ClaimAnalyzer } from './claim-analyzer/claim-analyzer';
import { CombinedReview } from './combined-review/combined-review';

export const routes: Routes = [
  {
    path: '',
    redirectTo: 'dashboard',
    pathMatch: 'full'
  },
  {
    path: 'dashboard',
    component: Dashboard,
    title: 'Dashboard | AI Health Guardian'
  },
  {
    path: 'claim-readiness',
    component: ClaimReadiness,
    title: 'Claim Readiness | AI Health Guardian'
  },
  {
    path: 'claim-appeal',
    component: ClaimAppeal,
    title: 'Claim Appeal | AI Health Guardian'
  },
  {
    path: 'policy-comparison',
    component: PolicyComparison,
    title: 'Policy Comparison | AI Health Guardian'
  },
  {
  path: 'policy-analyzer',
  component: PolicyAnalyzer,
  title: 'Policy Analyzer | AI Health Guardian'
},
{
  path: 'hospital-bill',
  component: HospitalBill,
  title: 'Hospital Bill Analyzer | AI Health Guardian'
},
{
  path: 'claim-analyzer',
  component: ClaimAnalyzer,
  title: 'Insurance Claim Analyzer | AI Health Guardian'
},
{
  path: 'combined-review',
  component: CombinedReview,
  title: 'Combined Claim Review | AI Health Guardian'
},
];