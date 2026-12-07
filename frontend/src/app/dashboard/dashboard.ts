import {
  Component,
  OnInit,
  inject,
  signal
} from '@angular/core';

import {
  HttpClient
} from '@angular/common/http';

import {
  RouterLink
} from '@angular/router';


interface HealthResponse {
  status: string;
  application: string;
}


interface DashboardFeature {
  id: number;
  title: string;
  category: string;
  description: string;
  icon: string;
  route: string;
  color: string;
  badge: string;
}


@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [RouterLink],
  templateUrl: './dashboard.html',
  styleUrl: './dashboard.scss'
})
export class Dashboard implements OnInit {

  private readonly http = inject(HttpClient);

  private readonly healthUrl =
    'http://localhost:8000/health';

  backendStatus = signal('checking');

  readonly features: DashboardFeature[] = [

    {
      id: 1,
      title: 'Insurance Policy Analyzer',
      category: 'POLICY INTELLIGENCE',
      description:
        'Understand policy conditions, waiting periods, exclusions, and important insurance details.',
      icon: '📄',
      route: '/policy-analyzer',
      color: 'blue',
      badge: 'Policy Analysis'
    },

    {
      id: 2,
      title: 'Hospital Bill Analyzer',
      category: 'BILL INTELLIGENCE',
      description:
        'Review hospital expenses, verify calculations, and identify charges requiring clarification.',
      icon: '🏥',
      route: '/hospital-bill',
      color: 'cyan',
      badge: 'Bill Review'
    },

    {
      id: 3,
      title: 'Insurance Claim Analyzer',
      category: 'CLAIM INTELLIGENCE',
      description:
        'Understand insurance claim decisions, financial deductions, and settlement details.',
      icon: '💰',
      route: '/claim-analyzer',
      color: 'purple',
      badge: 'Claim Analysis'
    },

    {
      id: 4,
      title: 'Combined Claim Review',
      category: 'DOCUMENT INTELLIGENCE',
      description:
        'Review insurance policies, hospital bills, and claim letters together.',
      icon: '🔗',
      route: '/combined-review',
      color: 'teal',
      badge: 'Combined Review'
    },

    {
      id: 5,
      title: 'Claim Readiness Checker',
      category: 'DOCUMENT READINESS',
      description:
        'Check document preparation and identify information that may be missing before submitting a claim.',
      icon: '📋',
      route: '/claim-readiness',
      color: 'orange',
      badge: 'Preparation'
    },

    {
      id: 6,
      title: 'Claim Appeal Assistant',
      category: 'APPEAL ASSISTANCE',
      description:
        'Prepare reconsideration requests, review disputed deductions, and generate appeal letters.',
      icon: '📝',
      route: '/claim-appeal',
      color: 'pink',
      badge: 'Appeal Drafting'
    },

    {
      id: 7,
      title: 'Insurance Policy Comparison',
      category: 'ADVANCED POLICY ANALYSIS',
      description:
        'Compare two insurance policies side by side and identify differences in extracted conditions.',
      icon: '⚖️',
      route: '/policy-comparison',
      color: 'indigo',
      badge: 'Policy Comparison'
    }

  ];


  ngOnInit(): void {
    this.checkBackendHealth();
  }


  checkBackendHealth(): void {

    this.backendStatus.set('checking');

    this.http.get<HealthResponse>(
      this.healthUrl
    ).subscribe({

      next: response => {

        this.backendStatus.set(
          response.status === 'healthy'
            ? 'healthy'
            : 'unavailable'
        );

      },

      error: () => {

        this.backendStatus.set('unavailable');

      }

    });
  }


  getBackendStatusLabel(): string {

    switch (this.backendStatus()) {

      case 'healthy':
        return 'All Systems Operational';

      case 'checking':
        return 'Checking Backend...';

      default:
        return 'Backend Unavailable';
    }
  }

}